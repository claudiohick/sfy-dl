from dataclasses import dataclass, field
import re


@dataclass(frozen=True)
class Track:
    id: str
    uri: str
    title: str
    artists: list[str] = field(default_factory=list)
    album: str | None = None
    duration_ms: int = 0
    cover_url: str | None = None

    @property
    def primary_artist(self) -> str:
        return self.artists[0] if self.artists else "Unknown Artist"

    @classmethod
    def clean_id(cls, track_id_or_uri: str) -> str:
        """Extracts clean base62 Spotify ID from ID, URI (spotify:track:ID) or URL."""
        val = track_id_or_uri.strip()
        if val.startswith("spotify:track:"):
            return val.split("spotify:track:")[-1].split("?")[0]
        if "open.spotify.com/track/" in val:
            return val.split("open.spotify.com/track/")[-1].split("?")[0].split("/")[0]
        # Match standard 22 character base62 ID or alphanumeric ID
        match = re.search(r"[a-zA-Z0-9]{22}", val)
        if match:
            return match.group(0)
        return val
