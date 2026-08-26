import pytest
from pathlib import Path
from spotify_media.api import SpotifyMedia
from spotify_media.models.track import Track
from spotify_media.errors import SpotifyAuthError, SpotifySearchError


@pytest.mark.asyncio
async def test_api_search_real_mock_session():
    """Validates public API search returns normalized Track models."""
    spotify = SpotifyMedia()
    tracks = await spotify.search("Daft Punk Get Lucky", limit=3)
    assert len(tracks) > 0
    first = tracks[0]
    assert isinstance(first, Track)
    assert first.id
    assert first.uri.startswith("spotify:track:")
    assert "Daft Punk" in first.artists or "Pharrell Williams" in first.artists
    assert first.duration_ms > 0


@pytest.mark.asyncio
async def test_api_get_track_real():
    """Validates get_track by direct ID."""
    spotify = SpotifyMedia()
    # Numb track ID
    track = await spotify.get_track("2nLtzopw4rPReszdYBJU6h")
    assert track.id == "2nLtzopw4rPReszdYBJU6h"
    assert "Linkin Park" in track.artists
    assert "Numb" in track.title
