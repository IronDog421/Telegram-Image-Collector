from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    project_root: Path
    data_dir: Path
    images_dir: Path
    db_path: Path
    schema_path: Path
    timezone_name: str
    bot_token: str | None


def load_settings(*, require_bot_token: bool = False) -> Settings:
    project_root = Path(__file__).resolve().parents[2]
    load_dotenv(project_root / ".env")

    data_dir = project_root / "data"
    settings = Settings(
        project_root=project_root,
        data_dir=data_dir,
        images_dir=data_dir / "images",
        db_path=data_dir / "bot_data.sqlite",
        schema_path=Path(__file__).resolve().parent / "sql" / "schema.sql",
        timezone_name=os.getenv("APP_TIMEZONE", "Europe/Madrid"),
        bot_token=os.getenv("BOT_TOKEN"),
    )

    if require_bot_token and not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is not set. Configure it in .env or environment variables.")

    return settings
