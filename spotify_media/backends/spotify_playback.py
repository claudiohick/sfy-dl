import asyncio
import logging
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

    def _sync_download(self, clean_track_id: str, destination: Path) -> Path:
        try:
            spotify_id = TrackId.from_base62(clean_track_id)
        except Exception as exc:
            raise SpotifyTrackNotFoundError(f"Invalid Spotify Track ID format: '{clean_track_id}'") from exc

        try:
            session = self.session_manager.get_session()
            quality = VorbisOnlyAudioQuality(AudioQuality.VERY_HIGH)
            logger.debug("Requesting content feeder for track %s...", clean_track_id)
            content = session.content_feeder().load(spotify_id, quality, False, None)
        except Exception as exc:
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

            logger.info("Successfully downloaded track %s -> %s (%.2f MB)", clean_track_id, destination, total_bytes / (1024 * 1024))
            return destination

        except Exception as exc:
            if destination.exists():
                destination.unlink(missing_ok=True)
            if isinstance(exc, (SpotifyPlaybackError, SpotifyDownloadError, SpotifyTrackNotFoundError)):
                raise
            raise SpotifyDownloadError(f"Error while writing audio stream to {destination}: {exc}") from exc

    async def download_track(
        self,
        track_id: str,
        destination: Path,
    ) -> Path:
        clean_id = Track.clean_id(track_id)
        # Execute blocking socket stream reads in async thread pool
        return await asyncio.to_thread(self._sync_download, clean_id, destination)
