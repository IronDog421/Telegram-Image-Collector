from __future__ import annotations

from datetime import datetime
import re
from zoneinfo import ZoneInfo


def sanitize_file_part(value: str) -> str:
    safe_value = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._-")
    return safe_value or "unknown"


def build_user_fullname(
    *,
    user_id: int,
    username: str | None,
    first_name: str | None,
    last_name: str | None,
) -> str:
    parts = [part.strip() for part in (first_name, last_name) if part and part.strip()]
    full_name = " ".join(parts) if parts else (username or f"user_{user_id}")
    return sanitize_file_part(full_name)


def build_image_filename(
    *,
    user_id: int,
    username: str | None,
    first_name: str | None,
    last_name: str | None,
    file_id: str,
    timezone_name: str,
) -> str:
    user_fullname = build_user_fullname(
        user_id=user_id,
        username=username,
        first_name=first_name,
        last_name=last_name,
    )
    timestamp = datetime.now(ZoneInfo(timezone_name)).strftime("%Y%m%d_%H%M%S_%f")
    safe_file_id = sanitize_file_part(file_id)
    return f"{user_fullname}_{timestamp}_photo_{safe_file_id}.jpg"
