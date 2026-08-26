import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from spotify_media.client.auth import SpotifyWebAuth
from spotify_media.client.search import SpotifySearchClient
from spotify_media.client.playback import SpotifyPlaybackSession
from spotify_media.errors import SpotifyAuthError, SpotifySearchError, SpotifyPlaybackError


@pytest.mark.asyncio
async def test_auth_missing_credentials(monkeypatch):
    monkeypatch.delenv("SPOTIFY_CLIENT_ID", raising=False)
    monkeypatch.delenv("SPOTIFY_CLIENT_SECRET", raising=False)
    auth = SpotifyWebAuth(client_id=None, client_secret=None)
    with pytest.raises(SpotifyAuthError, match="Missing SPOTIFY_CLIENT_ID"):
        await auth.get_access_token()


@pytest.mark.asyncio
async def test_search_empty_query():
    auth = SpotifyWebAuth(client_id="test", client_secret="test")
    client = SpotifySearchClient(auth=auth)
    with pytest.raises(SpotifySearchError, match="cannot be empty"):
        await client.search("")


@pytest.mark.asyncio
async def test_search_success_mock():
    auth = SpotifyWebAuth(client_id="test", client_secret="test")
    auth.get_access_token = AsyncMock(return_value="mock_token")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "tracks": {
            "items": [
                {
                    "id": "abc1234567890123456789",
                    "uri": "spotify:track:abc1234567890123456789",
                    "name": "Mock Title",
                    "artists": [{"name": "Mock Artist"}],
                    "album": {"name": "Mock Album", "images": [{"url": "http://cover.jpg"}]},
                    "duration_ms": 180000,
                }
            ],
            "total": 1,
        }
    }

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        client = SpotifySearchClient(auth=auth)
        res = await client.search("Mock Query")

        assert len(res) == 1
        assert res[0].title == "Mock Title"
        assert res[0].primary_artist == "Mock Artist"
        assert res[0].cover_url == "http://cover.jpg"


def test_playback_missing_credentials_file(tmp_path):
    missing_file = tmp_path / "non_existent_creds.json"
    session_mgr = SpotifyPlaybackSession(credentials_file=missing_file)
    with pytest.raises(SpotifyAuthError, match="Playback credentials file not found"):
        session_mgr.get_session()
