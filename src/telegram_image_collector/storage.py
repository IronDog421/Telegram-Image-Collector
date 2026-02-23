from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Sequence


class Storage:
    def __init__(self, db_path: Path, schema_path: Path) -> None:
        self.db_path = db_path
        self.schema_path = schema_path

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(self.schema_path.read_text(encoding="utf-8"))
            self._run_migrations(conn)
            conn.commit()

    def _run_migrations(self, conn: sqlite3.Connection) -> None:
        user_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }
        if "last_name" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN last_name TEXT")

        conn.execute("CREATE INDEX IF NOT EXISTS idx_images_user_id ON images(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_images_received_at ON images(received_at)")

    def get_connection(self) -> sqlite3.Connection:
        return self._connect()

    def upsert_user(
        self,
        *,
        user_id: int,
        username: str | None,
        first_name: str | None,
        last_name: str | None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = excluded.username,
                    first_name = excluded.first_name,
                    last_name = excluded.last_name
                """,
                (user_id, username, first_name, last_name),
            )
            conn.commit()

    def insert_image(
        self,
        *,
        user_id: int,
        file_id: str,
        file_path: str,
        file_size: int | None,
        width: int | None,
        height: int | None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO images (user_id, file_id, file_path, file_size, width, height)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, file_id, file_path, file_size, width, height),
            )
            conn.commit()

    def count_user_images(self, user_id: int) -> int:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS total FROM images WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return int(row["total"] if row else 0)

    def count_images(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS total FROM images").fetchone()
            return int(row["total"] if row else 0)

    def fetch_images(
        self,
        *,
        page: int,
        per_page: int,
        oldest_first: bool,
    ) -> list[sqlite3.Row]:
        order = "ASC" if oldest_first else "DESC"
        offset = max(page - 1, 0) * per_page
        with self._connect() as conn:
            return conn.execute(
                f"""
                SELECT
                    i.image_id,
                    i.user_id,
                    i.file_path,
                    i.file_size,
                    i.width,
                    i.height,
                    i.received_at,
                    u.username,
                    u.first_name,
                    u.last_name
                FROM images i
                LEFT JOIN users u ON u.user_id = i.user_id
                ORDER BY i.received_at {order}, i.image_id {order}
                LIMIT ? OFFSET ?
                """,
                (per_page, offset),
            ).fetchall()

    def fetch_image_file_path(self, image_id: int) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT file_path FROM images WHERE image_id = ?",
                (image_id,),
            ).fetchone()
            return str(row["file_path"]) if row else None

    def delete_images(self, image_ids: Sequence[int]) -> int:
        image_ids = sorted(set(int(image_id) for image_id in image_ids))
        if not image_ids:
            return 0

        placeholders = ",".join("?" for _ in image_ids)
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT image_id FROM images WHERE image_id IN ({placeholders})",
                image_ids,
            ).fetchall()
            conn.executemany(
                "DELETE FROM images WHERE image_id = ?",
                [(row["image_id"],) for row in rows],
            )
            conn.commit()
            return len(rows)

    def create_backup(self) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.db_path.with_name(f"{self.db_path.stem}.backup_{timestamp}{self.db_path.suffix}")
        backup_path.write_bytes(self.db_path.read_bytes())
        return backup_path

    def reset_storage(self, *, images_dir: Path | None = None, delete_images: bool = True) -> None:
        if self.db_path.exists():
            self.db_path.unlink()

        if not delete_images:
            return

        target_images_dir = images_dir or self.db_path.parent / "images"
        if target_images_dir.exists() and target_images_dir.is_dir():
            shutil.rmtree(target_images_dir)
