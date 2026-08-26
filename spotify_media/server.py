import os
import logging
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from .api import SpotifyMedia
from .errors import (
    SpotifyMediaError,
    SpotifyAuthError,
    SpotifySearchError,
    SpotifyTrackNotFoundError,
    SpotifyPlaybackError,
    SpotifyDownloadError,
)

logger = logging.getLogger("spotify_media.server")

# Instância global gerenciada pelo lifespan
spotify_client: SpotifyMedia | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global spotify_client
    logger.info("Initializing SpotifyMedia service in memory...")
    output_dir = os.environ.get("SPOTIFY_OUTPUT_DIR", "downloads")
    spotify_client = SpotifyMedia(output_dir=output_dir)
    yield
    logger.info("Shutting down SpotifyMedia service...")


app = FastAPI(
    title="Spotify Media Sidecar API",
    description="Local microservice for Spotify search and high-speed direct audio download.",
    version="0.1.0",
    lifespan=lifespan,
)


class TrackResponse(BaseModel):
    id: str
    uri: str
    title: str
    artists: list[str]
    album: str | None = None
    duration_ms: int = 0
    cover_url: str | None = None


class SearchResponse(BaseModel):
    query: str
    total: int
    tracks: list[TrackResponse]


class DownloadResponse(BaseModel):
    track_id: str
    file_path: str
    filename: str
    size_bytes: int
    size_mb: float


@app.get("/health")
async def health():
    return {"status": "ok", "service": "spotify_media"}


@app.get("/search", response_model=SearchResponse)
async def search_tracks(
    q: str = Query(..., description="Search query string"),
    limit: int = Query(5, ge=1, le=50, description="Max results"),
):
    if not spotify_client:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        tracks = await spotify_client.search(query=q, limit=limit)
        items = [
            TrackResponse(
                id=t.id,
                uri=t.uri,
                title=t.title,
                artists=t.artists,
                album=t.album,
                duration_ms=t.duration_ms,
                cover_url=t.cover_url,
            )
            for t in tracks
        ]
        return SearchResponse(query=q, total=len(items), tracks=items)
    except SpotifySearchError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except SpotifyMediaError as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/track/{track_id}", response_model=TrackResponse)
async def get_track(track_id: str):
    if not spotify_client:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        t = await spotify_client.get_track(track_id)
        return TrackResponse(
            id=t.id,
            uri=t.uri,
            title=t.title,
            artists=t.artists,
            album=t.album,
            duration_ms=t.duration_ms,
            cover_url=t.cover_url,
        )
    except SpotifyTrackNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except SpotifyMediaError as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/download/{track_id}", response_model=DownloadResponse)
async def download_track(
    track_id: str,
    output_dir: str | None = None,
):
    """Downloads track directly from Spotify and returns local file metadata."""
    if not spotify_client:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        file_path = await spotify_client.download(track_id, output_dir=output_dir)
        size = file_path.stat().st_size
        return DownloadResponse(
            track_id=track_id,
            file_path=str(file_path.resolve()),
            filename=file_path.name,
            size_bytes=size,
            size_mb=round(size / (1024 * 1024), 2),
        )
    except SpotifyTrackNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except (SpotifyPlaybackError, SpotifyDownloadError) as exc:
        raise HTTPException(status_code=502, detail=f"Playback/Download failed: {exc}")
    except SpotifyMediaError as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/stream/{track_id}")
async def stream_audio_file(track_id: str):
    """Downloads (if not cached) and streams the .ogg audio file directly via HTTP."""
    if not spotify_client:
        raise HTTPException(status_code=503, detail="Service not initialized")

    try:
        file_path = await spotify_client.download(track_id)
        return FileResponse(
            path=str(file_path.resolve()),
            media_type="audio/ogg",
            filename=file_path.name,
        )
    except SpotifyMediaError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
