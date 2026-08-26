import logging
import httpx
from ..errors import SpotifySearchError
from ..models.track import Track
from ..models.search_result import SearchResult
from .auth import SpotifyWebAuth

logger = logging.getLogger(__name__)


class SpotifySearchClient:
    """Performs search and metadata queries against Spotify Web API."""

    SEARCH_URL = "https://api.spotify.com/v1/search"
    TRACK_URL = "https://api.spotify.com/v1/tracks"

    def __init__(self, auth: SpotifyWebAuth):
        self.auth = auth

    def _normalize_track_item(self, item: dict) -> Track:
        images = item.get("album", {}).get("images", [])
        cover_url = images[0]["url"] if images else None
        artists = [a["name"] for a in item.get("artists", [])]
        album_name = item.get("album", {}).get("name")

        return Track(
            id=item["id"],
            uri=item.get("uri", f"spotify:track:{item['id']}"),
            title=item.get("name", "Unknown Title"),
            artists=artists,
            album=album_name,
            duration_ms=item.get("duration_ms", 0),
            cover_url=cover_url,
        )

    async def search(self, query: str, limit: int = 10) -> SearchResult:
        if not query or not query.strip():
            raise SpotifySearchError("Search query cannot be empty.")

        limit = max(1, min(limit, 50))
        token = await self.auth.get_access_token()

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    self.SEARCH_URL,
                    headers={"Authorization": f"Bearer {token}"},
                    params={"q": query.strip(), "type": "track", "limit": limit},
                )

            if response.status_code != 200:
                raise SpotifySearchError(
                    f"Search API returned error status {response.status_code}: {response.text}"
                )

            data = response.json()
            tracks_data = data.get("tracks", {})
            items = tracks_data.get("items", [])
            total = tracks_data.get("total", len(items))

            tracks = [self._normalize_track_item(item) for item in items if item]
            logger.info("Search for '%s' returned %d tracks (total available: %d)", query, len(tracks), total)
            return SearchResult(query=query, tracks=tracks, total=total)

        except httpx.RequestError as exc:
            raise SpotifySearchError(f"Network error during search query '{query}': {exc}") from exc

    async def get_track(self, track_id: str) -> Track:
        clean_id = Track.clean_id(track_id)
        if not clean_id:
            raise SpotifySearchError(f"Invalid track ID: {track_id}")

        token = await self.auth.get_access_token()
        url = f"{self.TRACK_URL}/{clean_id}"

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {token}"},
                )

            if response.status_code == 404:
                raise SpotifySearchError(f"Track not found with ID '{clean_id}'")
            if response.status_code != 200:
                raise SpotifySearchError(
                    f"Get track API returned error status {response.status_code}: {response.text}"
                )

            item = response.json()
            return self._normalize_track_item(item)

        except httpx.RequestError as exc:
            raise SpotifySearchError(f"Network error while fetching track '{clean_id}': {exc}") from exc
