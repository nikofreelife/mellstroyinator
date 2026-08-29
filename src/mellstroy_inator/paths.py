from __future__ import annotations

import os
from pathlib import Path


def user_data_dir() -> Path:
    override = os.environ.get("MELLSTROY_INATOR_DATA")
    if override:
        path = Path(override)
    else:
        path = Path.home() / ".local" / "share" / "mellstroy-inator"
    path.mkdir(parents=True, exist_ok=True)
    return path


def samples_dir() -> Path:
    path = user_data_dir() / "samples"
    path.mkdir(parents=True, exist_ok=True)
    return path


def stems_dir() -> Path:
    path = user_data_dir() / "stems"
    path.mkdir(parents=True, exist_ok=True)
    return path


def unique_dir() -> Path:
    path = user_data_dir() / "unique"
    path.mkdir(parents=True, exist_ok=True)
    return path


def exports_dir() -> Path:
    path = user_data_dir() / "exports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def demo_dir() -> Path:
    path = user_data_dir() / "demo"
    path.mkdir(parents=True, exist_ok=True)
    return path
