import os
import time
import logging
from pathlib import Path
from librespot.core import Session
from ..errors import SpotifyAuthError, SpotifyPlaybackError

logger = logging.getLogger(__name__)


class SpotifyPlaybackSession:
    """Manages persistent librespot playback connection with bounded retries and backoff."""

    def __init__(
        self,
        credentials_file: str | Path | None = None,
        max_retries: int = 4,
        base_backoff_sec: float = 0.5,
    ):
        self.credentials_file = Path(
            credentials_file
            or os.environ.get("SPOTIFY_CREDENTIALS_FILE")
            or "credentials.json"
        )
        self.max_retries = max_retries
        self.base_backoff_sec = base_backoff_sec
        self._session: Session | None = None

    def _create_session_with_retries(self) -> Session:
        if not self.credentials_file.exists():
            raise SpotifyAuthError(
                f"Playback credentials file not found at: {self.credentials_file.resolve()}. "
                "Run initial OAuth authentication to create credentials.json"
            )

        last_err: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug("Connecting librespot session (attempt %d/%d)...", attempt, self.max_retries)
                # Suppress verbose internal librespot logs unless debug
                logging.getLogger("librespot").setLevel(logging.WARNING)
                session = Session.Builder().stored_file(str(self.credentials_file)).create()
                logger.info("Connected librespot session as '%s'", session.username())
                return session
            except (ConnectionRefusedError, OSError, RuntimeError) as exc:
                last_err = exc
                if attempt == self.max_retries:
                    break
                sleep_time = self.base_backoff_sec * (2 ** (attempt - 1))
                logger.warning(
                    "Spotify access point connection attempt %d failed (%s). Retrying in %.2fs...",
                    attempt,
                    exc,
                    sleep_time,
                )
                time.sleep(sleep_time)

        raise SpotifyPlaybackError(
            f"Failed to connect to Spotify playback service after {self.max_retries} attempts: {last_err}"
        ) from last_err

    def get_session(self) -> Session:
        """Returns active session or creates a new one if not connected."""
        if self._session is None or not getattr(self._session, "is_valid", lambda: True)():
            self._session = self._create_session_with_retries()
        return self._session

    def reset(self) -> None:
        """Discard the cached session so the next get_session() call reconnects.

        Call this whenever a network error suggests the session has gone stale
        (e.g. ConnectionResetError, Bad file descriptor) to force a fresh
        librespot connection instead of reusing a broken socket.
        """
        if self._session is not None:
            try:
                self._session.close()
            except Exception:
                pass
            finally:
                self._session = None
        logger.debug("Librespot session reset; will reconnect on next get_session() call.")

    def close(self) -> None:
        if self._session is not None:
            try:
                self._session.close()
            except Exception as exc:
                logger.debug("Error closing session: %s", exc)
            finally:
                self._session = None
