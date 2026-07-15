"""Resolve writable application paths for source and frozen builds."""

import sys
from pathlib import Path


def app_root() -> Path:
    """Return the folder that should hold user-editable runtime files."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def env_path() -> Path:
    return app_root() / ".env"


def database_path() -> Path:
    return app_root() / "data" / "travel.db"
