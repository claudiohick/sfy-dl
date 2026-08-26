from pathlib import Path
from ..models.track import Track


class OutputStorage:
    """Manages output directory and track file path generation."""

    def __init__(self, default_dir: str | Path = "."):
        self.default_dir = Path(default_dir)

    def resolve_destination(
        self,
        track_id: str,
        output_dir: str | Path | None = None,
        extension: str = "ogg",
    ) -> Path:
        target_dir = Path(output_dir) if output_dir is not None else self.default_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        clean_ext = extension.lstrip(".")
        return target_dir / f"{track_id}.{clean_ext}"
