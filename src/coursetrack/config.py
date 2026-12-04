"""Paths and constants. Everything is local — no cloud sync."""

from pathlib import Path

# Project root: src/coursetrack/config.py -> parents[2] is course-track/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DB_PATH = PROJECT_ROOT / "tracker.db"