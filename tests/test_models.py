import pytest
from spotify_media.models.track import Track
from spotify_media.models.search_result import SearchResult


def test_track_clean_id_raw():
    assert Track.clean_id("2nLtzopw4rPReszdYBJU6h") == "2nLtzopw4rPReszdYBJU6h"


def test_track_clean_id_uri():
    assert Track.clean_id("spotify:track:2nLtzopw4rPReszdYBJU6h") == "2nLtzopw4rPReszdYBJU6h"


def test_track_clean_id_url():
    url = "https://open.spotify.com/track/2nLtzopw4rPReszdYBJU6h?si=abcdef"
    assert Track.clean_id(url) == "2nLtzopw4rPReszdYBJU6h"


def test_track_primary_artist():
    track = Track(
        id="123",
        uri="spotify:track:123",
        title="Test Song",
        artists=["Artist A", "Artist B"],
    )
    assert track.primary_artist == "Artist A"


def test_track_primary_artist_empty():
    track = Track(
        id="123",
        uri="spotify:track:123",
        title="Test Song",
        artists=[],
    )
    assert track.primary_artist == "Unknown Artist"


def test_search_result_iteration():
    t1 = Track(id="1", uri="spotify:track:1", title="S1")
    t2 = Track(id="2", uri="spotify:track:2", title="S2")
    res = SearchResult(query="test", tracks=[t1, t2], total=2)

    assert len(res) == 2
    assert res[0] == t1
    assert list(res) == [t1, t2]
