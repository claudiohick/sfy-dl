import os
import logging
import asyncio
import subprocess
import sys
from pathlib import Path
from .models.track import Track
from .client.auth import SpotifyWebAuth
from .client.search import SpotifySearchClient
from .backends.spotify_playback import PlaybackBackend
from .storage.output import OutputStorage
from .errors import SpotifyDownloadError

logger = logging.getLogger(__name__)


def _auto_load_dotenv(env_path: Path = Path(".env")) -> None:
    """Loads environment variables from .env if present and not already set."""
    if not env_path.exists():
        return
    try:
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))
    except Exception as exc:
        logger.debug("Failed reading .env file: %s", exc)


class SpotifyMedia:
    """
    Public interface for Spotify search, metadata and direct audio download.

    Example:
        spotify = SpotifyMedia()
        tracks = await spotify.search("Linkin Park Numb", limit=5)
        path = await spotify.download(tracks[0].id)
    """

    def __init__(
        self,
        client_id: str | None = None,
        client_secret: str | None = None,
        credentials_file: str | Path | None = None,
        output_dir: str | Path = ".",
        backend: PlaybackBackend | None = None,
    ):
        _auto_load_dotenv()
        self.auth = SpotifyWebAuth(client_id=client_id, client_secret=client_secret)
        self.search_client = SpotifySearchClient(auth=self.auth)
        self.storage = OutputStorage(default_dir=output_dir)

        self._download_slots = asyncio.Semaphore(1)
        self._isolated_downloads = backend is None
        self._credentials_file = credentials_file
        if backend is not None:
            self.backend = backend
        else:
            self.backend = None

    async def search(
        self,
        query: str,
        limit: int = 10,
    ) -> list[Track]:
        """
        Search for Spotify tracks matching query.

        Args:
            query: Song name, artist or search keywords.
            limit: Maximum number of results to return (default: 10).

        Returns:
            List of normalized Track objects.
        """
        result = await self.search_client.search(query=query, limit=limit)
        return result.tracks

    async def get_track(
        self,
        track_id: str,
    ) -> Track:
        """
        Get metadata for a specific track by ID or URI.

        Args:
            track_id: Spotify track ID, URI (spotify:track:...) or open.spotify.com URL.

        Returns:
            Normalized Track object.
        """
        return await self.search_client.get_track(track_id=track_id)

    async def download(
        self,
        track_id: str,
        output_dir: str | Path | None = None,
    ) -> Path:
        """
        Download raw audio directly from Spotify infrastructure.

        Args:
            track_id: Spotify track ID, URI or URL.
            output_dir: Optional custom destination folder.

        Returns:
            Path to downloaded audio file (.ogg).
        """
        clean_id = Track.clean_id(track_id)
        dest_path = self.storage.resolve_destination(
            track_id=clean_id,
            output_dir=output_dir,
            extension="ogg",
        )
        if not self._isolated_downloads:
            return await self.backend.download_track(
                track_id=clean_id,
                destination=dest_path,
            )

        timeout_sec = int(os.environ.get("SPOTIFY_DOWNLOAD_TIMEOUT_SEC", "40"))
        async with self._download_slots:
            try:
                result = await asyncio.to_thread(
                    subprocess.run,
                    [sys.executable, "-m", "spotify_media.download_worker", clean_id, str(dest_path)],
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                    check=False,
                    env={
                        **os.environ,
                        **({"SPOTIFY_CREDENTIALS_FILE": str(self._credentials_file)}
                           if self._credentials_file else {}),
                    },
                )
            except subprocess.TimeoutExpired as exc:
                dest_path.unlink(missing_ok=True)
                raise SpotifyDownloadError(
                    f"Spotify download timed out after {timeout_sec}s for track '{clean_id}'"
                ) from exc

            if result.returncode != 0:
                dest_path.unlink(missing_ok=True)
                detail = result.stderr.strip()[-1000:] or f"worker exited {result.returncode}"
                raise SpotifyDownloadError(
                    f"Spotify download failed for track '{clean_id}': {detail}"
                )

            if not dest_path.is_file() or dest_path.stat().st_size == 0:
                raise SpotifyDownloadError(
                    f"Spotify download returned no audio for track '{clean_id}'"
                )
            return dest_path
