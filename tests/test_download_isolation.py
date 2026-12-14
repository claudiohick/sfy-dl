import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from spotify_media.api import SpotifyMedia
from spotify_media.errors import SpotifyDownloadError


@pytest.mark.asyncio
async def test_download_timeout_does_not_block_next_request(tmp_path, monkeypatch):
    calls = 0

    def worker(args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise subprocess.TimeoutExpired(args, kwargs["timeout"])
        Path(args[-1]).write_bytes(b"audio")
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr("spotify_media.api.subprocess.run", worker)
    media = SpotifyMedia()
    track_id = "5t1mbBJVgO8MMnLL4glcE6"

    with pytest.raises(SpotifyDownloadError, match="timed out"):
        await media.download(track_id, output_dir=tmp_path)

    result = await media.download(track_id, output_dir=tmp_path)
    assert result.read_bytes() == b"audio"
    assert calls == 2
