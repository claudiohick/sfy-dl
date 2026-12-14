"""Run one playback download in a disposable process."""

import asyncio
import sys
from pathlib import Path

from .backends.spotify_playback import LibrespotPlaybackBackend


async def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: download_worker TRACK_ID DESTINATION")
    backend = LibrespotPlaybackBackend()
    await backend.download_track(sys.argv[1], Path(sys.argv[2]))


if __name__ == "__main__":
    asyncio.run(main())
