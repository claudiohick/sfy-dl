import asyncio
import logging
import threading
from pathlib import Path
from typing import Protocol
from librespot.audio.decoders import VorbisOnlyAudioQuality, AudioQuality
from librespot.metadata import TrackId
from ..models.track import Track
from ..errors import SpotifyPlaybackError, SpotifyDownloadError, SpotifyTrackNotFoundError
from ..client.playback import SpotifyPlaybackSession

logger = logging.getLogger(__name__)


class PlaybackBackend(Protocol):
    """Protocol for pluggable audio playback/download backends."""

    async def download_track(
        self,
        track_id: str,
        destination: Path,
    ) -> Path:
        """Downloads direct audio stream of given track to destination path."""
        ...


class LibrespotPlaybackBackend:
    """Direct Spotify playback backend using librespot."""

    def __init__(
        self,
        session_manager: SpotifyPlaybackSession | None = None,
        chunk_size: int = 65536,
    ):
        self.session_manager = session_manager or SpotifyPlaybackSession()
        self.chunk_size = chunk_size
        # librespot Session is not thread-safe; serialize all downloads
        self._lock = threading.Lock()

    @staticmethod
    def _is_stale_session_error(exc: Exception) -> bool:
        """Return True when the error indicates the librespot session socket has gone stale."""
        msg = str(exc).lower()
        return (
            "connection reset" in msg
            or "connection aborted" in msg
            or "bad file descriptor" in msg
            or "errno 9" in msg
            or "broken pipe" in msg
            or "unpack requires a buffer" in msg
            or "struct.unpack" in msg
            or "packet" in msg
            or "failed reading packet" in msg
        )

    def _sync_download(self, clean_track_id: str, destination: Path) -> Path:
        try:
            spotify_id = TrackId.from_base62(clean_track_id)
        except Exception as exc:
            raise SpotifyTrackNotFoundError(f"Invalid Spotify Track ID format: '{clean_track_id}'") from exc

        for attempt in range(1, 3):  # at most 2 attempts: first with cached session, second with fresh one
            try:
                session = self.session_manager.get_session()
                quality = VorbisOnlyAudioQuality(AudioQuality.VERY_HIGH)
                logger.debug("Requesting content feeder for track %s (attempt %d)...", clean_track_id, attempt)
                content = session.content_feeder().load(spotify_id, quality, False, None)
            except Exception as exc:
                if attempt == 1 and self._is_stale_session_error(exc):
                    logger.warning(
                        "Stale librespot session detected (%s); resetting and retrying with fresh session...", exc
                    )
                    self.session_manager.reset()
                    continue
                raise SpotifyPlaybackError(
                    f"Failed to load Spotify audio stream for track '{clean_track_id}': {exc}"
                ) from exc

            if content is None or not hasattr(content, "input_stream") or content.input_stream is None:
                raise SpotifyPlaybackError(f"No audio stream returned for track '{clean_track_id}'.")

            try:
                destination.parent.mkdir(parents=True, exist_ok=True)
                raw_stream = content.input_stream.stream()
                total_bytes = 0
                with open(destination, "wb") as f:
                    while True:
                        chunk = raw_stream.read(self.chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        total_bytes += len(chunk)

                if total_bytes == 0:
                    if destination.exists():
                        destination.unlink(missing_ok=True)
                    raise SpotifyDownloadError(f"Downloaded stream was empty (0 bytes) for track '{clean_track_id}'.")

                logger.info(
                    "Successfully downloaded track %s -> %s (%.2f MB)",
                    clean_track_id, destination, total_bytes / (1024 * 1024),
                )
                return destination

            except (SpotifyPlaybackError, SpotifyDownloadError, SpotifyTrackNotFoundError):
                raise
            except Exception as exc:
                if destination.exists():
                    destination.unlink(missing_ok=True)
                # If this is a stale-session error during stream reads and we haven't retried yet,
                # reset and let the loop retry.
                if attempt == 1 and self._is_stale_session_error(exc):
                    logger.warning(
                        "Stale librespot session detected during stream read (%s); resetting and retrying...", exc
                    )
                    self.session_manager.reset()
                    continue
                raise SpotifyDownloadError(f"Error while writing audio stream to {destination}: {exc}") from exc

        # Should never reach here, but satisfy the type checker
        raise SpotifyPlaybackError(f"Exhausted download attempts for track '{clean_track_id}'.")

    async def download_track(
        self,
        track_id: str,
        destination: Path,
    ) -> Path:
        clean_id = Track.clean_id(track_id)
        # librespot Session is not thread-safe: run under lock to serialize access
        def _locked_download():
            with self._lock:
                return self._sync_download(clean_id, destination)
        return await asyncio.to_thread(_locked_download)

