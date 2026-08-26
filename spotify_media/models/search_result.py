from dataclasses import dataclass, field
from .track import Track


@dataclass(frozen=True)
class SearchResult:
    query: str
    tracks: list[Track] = field(default_factory=list)
    total: int = 0

    def __iter__(self):
        return iter(self.tracks)

    def __len__(self) -> int:
        return len(self.tracks)

    def __getitem__(self, index: int) -> Track:
        return self.tracks[index]
