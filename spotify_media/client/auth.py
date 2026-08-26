import os
import base64
import time
import logging
from pathlib import Path
import httpx
from ..errors import SpotifyAuthError

logger = logging.getLogger(__name__)


class SpotifyWebAuth:
    """Handles Client Credentials Flow token lifecycle for Spotify Web API."""

    TOKEN_URL = "https://accounts.spotify.com/api/token"

    def __init__(
        self,
        client_id: str | None = None,
        client_secret: str | None = None,
    ):
        self.client_id = client_id or os.environ.get("SPOTIFY_CLIENT_ID")
        self.client_secret = client_secret or os.environ.get("SPOTIFY_CLIENT_SECRET")
        self._access_token: str | None = None
        self._expires_at: float = 0.0

    @property
    def has_credentials(self) -> bool:
        return bool(self.client_id and self.client_secret)

    async def get_access_token(self) -> str:
        """Returns a valid access token, fetching or refreshing as necessary."""
        if not self.has_credentials:
            raise SpotifyAuthError(
                "Missing SPOTIFY_CLIENT_ID or SPOTIFY_CLIENT_SECRET. "
                "Provide them in constructor or environment variables."
            )

        if self._access_token and time.time() < (self._expires_at - 60):
            return self._access_token

        try:
            creds = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    self.TOKEN_URL,
                    headers={"Authorization": f"Basic {creds}"},
                    data={"grant_type": "client_credentials"},
                )

            if response.status_code != 200:
                raise SpotifyAuthError(
                    f"Spotify Web API authentication failed ({response.status_code}): {response.text}"
                )

            data = response.json()
            self._access_token = data["access_token"]
            expires_in = data.get("expires_in", 3600)
            self._expires_at = time.time() + expires_in
            logger.debug("Successfully refreshed Spotify Web API access token (expires in %ds)", expires_in)
            return self._access_token

        except httpx.RequestError as exc:
            raise SpotifyAuthError(f"Network error during Spotify Web API authentication: {exc}") from exc
