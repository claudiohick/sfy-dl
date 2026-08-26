import pytest
from pathlib import Path
from spotify_media.storage.output import OutputStorage


def test_storage_resolve_default(tmp_path):
    storage = OutputStorage(default_dir=tmp_path)
    dest = storage.resolve_destination("track123")
    assert dest == tmp_path / "track123.ogg"


def test_storage_resolve_custom_dir(tmp_path):
    storage = OutputStorage(default_dir=tmp_path)
    custom_dir = tmp_path / "subfolder"
    dest = storage.resolve_destination("track456", output_dir=custom_dir)
    assert dest == custom_dir / "track456.ogg"
    assert custom_dir.exists()
