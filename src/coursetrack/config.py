"""Paths and constants. Everything is local — no cloud sync."""

import os
from pathlib import Path

# Project root: src/coursetrack/config.py -> parents[2] is course-track/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Data lives in the user's data folder, not next to the code.
# This is what makes `pip install` / `pipx install` work from anywhere.
# A larger system can override it with an env var.
DATA_DIR = Path(
    os.environ.get(
        "COURSETRACK_DATA_DIR",
        Path.home() / ".local" / "share" / "course-track",
    )
)
DB_PATH = Path(os.environ.get("COURSETRACK_DB_PATH", DATA_DIR / "tracker.db"))