import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "bot_data.sqlite"
SCHEMA_PATH = Path(__file__).resolve().parent / "sql" / "schema.sql"


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def get_connection() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)
