from __future__ import annotations

import sqlite3
from pathlib import Path

from .config import load_settings
from .storage import Storage


_SETTINGS = load_settings(require_bot_token=False)
PROJECT_ROOT = _SETTINGS.project_root
DATA_DIR = _SETTINGS.data_dir
DB_PATH = _SETTINGS.db_path
SCHEMA_PATH = _SETTINGS.schema_path

_STORAGE = Storage(DB_PATH, SCHEMA_PATH)


def init_db() -> None:
    _STORAGE.initialize()


def get_connection() -> sqlite3.Connection:
    # Compatibility helper for scripts/tools that still use direct SQL access.
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_backup() -> Path:
    return _STORAGE.create_backup()


def reset_storage() -> None:
    # Emergency reset: full wipe of DB and image files.
    _STORAGE.reset_storage(images_dir=_SETTINGS.images_dir, delete_images=True)
