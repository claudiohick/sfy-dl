import sys
import asyncio
import argparse
from pathlib import Path
from .api import SpotifyMedia
from .errors import SpotifyMediaError


async def _run_search(args) -> None:
    spotify = SpotifyMedia()
    try:
        tracks = await spotify.search(args.query, limit=args.limit)
    except SpotifyMediaError as exc:
        print(f"Error during search: {exc}", file=sys.stderr)
        sys.exit(1)

    if not tracks:
        print(f"No tracks found for query: '{args.query}'")
        return

    for i, t in enumerate(tracks, 1):
        dur = t.duration_ms // 1000
        print(f"{i}. {', '.join(t.artists)} - {t.title}")
        print(f"   {t.album or 'Single'}")
        print(f"   {t.uri}")
        print()


async def _run_download(args) -> None:
    spotify = SpotifyMedia()
    track_id = args.track_id

    # If --query and --result were given instead of direct track_id
    if args.query:
        try:
            tracks = await spotify.search(args.query, limit=args.result)
            if not tracks or len(tracks) < args.result:
                print(f"Result #{args.result} not found for query '{args.query}'", file=sys.stderr)
                sys.exit(1)
            selected = tracks[args.result - 1]
            track_id = selected.id
            print(f"Selected: {', '.join(selected.artists)} - {selected.title} ({track_id})")
        except SpotifyMediaError as exc:
            print(f"Search failed: {exc}", file=sys.stderr)
            sys.exit(1)

    if not track_id:
        print("Please provide a track ID/URI or use --query and --result.", file=sys.stderr)
        sys.exit(1)

    try:
        dest = await spotify.download(track_id, output_dir=args.output_dir)
        size_mb = dest.stat().st_size / (1024 * 1024)
        print(f"Downloaded: {dest.resolve()} ({size_mb:.2f} MB)")
    except SpotifyMediaError as exc:
        print(f"Download failed: {exc}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m spotify_media",
        description="Spotify direct search and audio download CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcommand: search
    search_parser = subparsers.add_parser("search", help="Search for songs by query")
    search_parser.add_argument("query", help="Search term (e.g. 'Linkin Park Numb')")
    search_parser.add_argument("--limit", type=int, default=5, help="Number of results (default: 5)")

    # Subcommand: download
    download_parser = subparsers.add_parser("download", help="Download a track directly from Spotify")
    download_parser.add_argument("track_id", nargs="?", help="Spotify track ID, URI or URL")
    download_parser.add_argument("--query", "-q", help="Search query to select track from")
    download_parser.add_argument("--result", "-r", type=int, default=1, help="Result index to download when using --query (default: 1)")
    download_parser.add_argument("--output-dir", "-o", default=".", help="Output directory (default: current directory)")

    args = parser.parse_args()

    if args.command == "search":
        asyncio.run(_run_search(args))
    elif args.command == "download":
        asyncio.run(_run_download(args))


if __name__ == "__main__":
    main()
