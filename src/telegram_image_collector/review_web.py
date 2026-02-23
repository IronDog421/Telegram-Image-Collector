from __future__ import annotations

import argparse
import html
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlencode, urlparse

from .config import Settings, load_settings
from .storage import Storage


DEFAULT_PER_PAGE = 60


def _parse_int(value: str | None, default: int, minimum: int = 1) -> int:
    if value is None:
        return default
    try:
        parsed = int(value)
    except ValueError:
        return default
    return max(minimum, parsed)


def _safe_disk_path(project_root: Path, relative_file_path: str) -> Path | None:
    candidate = (project_root / relative_file_path).resolve()
    root = project_root.resolve()
    if candidate == root or root in candidate.parents:
        return candidate
    return None


def _build_user_label(row) -> str:
    username = row["username"] or ""
    first_name = row["first_name"] or ""
    last_name = row["last_name"] or ""
    full_name = " ".join(part for part in (first_name, last_name) if part)
    if username:
        return username
    if full_name:
        return full_name
    return f"user_{row['user_id']}"


def _build_html(
    *,
    settings: Settings,
    rows,
    total_count: int,
    page: int,
    per_page: int,
    oldest_first: bool,
    message: str,
) -> str:
    order_query = "1" if oldest_first else "0"
    cards: list[str] = []

    for row in rows:
        file_path = str(row["file_path"])
        disk_path = _safe_disk_path(settings.project_root, file_path)
        exists = bool(disk_path and disk_path.exists())
        user_label = _build_user_label(row)
        src = f"/image/{row['image_id']}" if exists else ""

        cards.append(
            f"""
            <article class="card">
              <label class="select">
                <input type="checkbox" name="image_id" value="{row['image_id']}">
                select
              </label>
              {"<img loading='lazy' src='" + src + "' alt='image " + str(row["image_id"]) + "'>" if exists else "<div class='missing'>Missing file on disk</div>"}
              <p class="meta">
                id={row['image_id']} | user={row['user_id']} | name={html.escape(user_label)}<br>
                size={row['file_size'] or "unknown"} | dim={row['width'] or "?"}x{row['height'] or "?"}<br>
                received={html.escape(str(row['received_at']))}
              </p>
              <p class="path">{html.escape(file_path)}</p>
            </article>
            """
        )

    prev_page = max(1, page - 1)
    next_page = page + 1
    prev_href = f"/?{urlencode({'page': prev_page, 'per_page': per_page, 'oldest_first': order_query})}"
    next_href = f"/?{urlencode({'page': next_page, 'per_page': per_page, 'oldest_first': order_query})}"
    toggle_order_href = f"/?{urlencode({'page': 1, 'per_page': per_page, 'oldest_first': '0' if oldest_first else '1'})}"
    message_html = f"<p class='message'>{html.escape(message)}</p>" if message else ""

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Image Review</title>
  <style>
    :root {{
      --bg: #f6f7fb;
      --fg: #111827;
      --muted: #4b5563;
      --card: #ffffff;
      --border: #d1d5db;
      --danger: #b91c1c;
      --danger-bg: #fee2e2;
      --primary: #1d4ed8;
      --primary-bg: #dbeafe;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 1rem;
      background: var(--bg);
      color: var(--fg);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    }}
    .wrap {{ max-width: 1400px; margin: 0 auto; }}
    h1 {{ margin: 0 0 0.5rem 0; }}
    .toolbar {{
      position: sticky;
      top: 0;
      z-index: 10;
      background: #fff;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.75rem;
      margin-bottom: 1rem;
    }}
    .message {{
      margin: 0.4rem 0 0.1rem 0;
      padding: 0.5rem;
      border: 1px solid var(--border);
      border-radius: 8px;
      background: #f8fafc;
    }}
    .toolbar .row {{ display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; }}
    .toolbar button, .toolbar a {{
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 0.45rem 0.7rem;
      background: #fff;
      color: var(--fg);
      text-decoration: none;
      cursor: pointer;
      font-size: 0.92rem;
    }}
    .toolbar .primary {{ border-color: var(--primary); background: var(--primary-bg); color: #0f172a; }}
    .toolbar .danger {{ border-color: var(--danger); background: var(--danger-bg); color: var(--danger); }}
    .summary {{ color: var(--muted); margin-bottom: 0.4rem; font-size: 0.95rem; }}
    .grid {{
      display: grid;
      gap: 1rem;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.7rem;
    }}
    .select {{ color: var(--muted); font-size: 0.9rem; display: inline-block; margin-bottom: 0.5rem; }}
    img {{
      width: 100%;
      height: 230px;
      object-fit: cover;
      border-radius: 8px;
      background: #0f172a;
      display: block;
      border: 1px solid #11182722;
    }}
    .missing {{
      width: 100%;
      height: 230px;
      border-radius: 8px;
      border: 1px dashed #f59e0b;
      background: #fffbeb;
      color: #92400e;
      display: grid;
      place-items: center;
      font-size: 0.95rem;
    }}
    .meta {{ font-size: 0.82rem; line-height: 1.45; margin: 0.55rem 0 0; }}
    .path {{ font-size: 0.78rem; color: var(--muted); margin: 0.35rem 0 0; word-break: break-all; }}
    @media (max-width: 600px) {{
      body {{ padding: 0.6rem; }}
      .toolbar {{ position: static; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Image Review</h1>
    <p class="summary">Total images in DB: {total_count} | Page: {page} | Per page: {per_page} | Order: {"oldest first" if oldest_first else "newest first"}</p>
    <form class="toolbar" method="post" action="/delete">
      <input type="hidden" name="page" value="{page}">
      <input type="hidden" name="per_page" value="{per_page}">
      <input type="hidden" name="oldest_first" value="{order_query}">
      <div class="row">
        <button type="button" onclick="toggleAll(true)">Select all on page</button>
        <button type="button" onclick="toggleAll(false)">Clear</button>
        <button type="submit" name="action" value="delete_db" class="danger">Delete selected (DB only)</button>
        <a class="primary" href="{toggle_order_href}">Toggle order</a>
        <a href="{prev_href}">Prev</a>
        <a href="{next_href}">Next</a>
      </div>
      <p class="summary">Note: Deletion removes DB records only. Files on disk are preserved.</p>
      {message_html}
      <section class="grid">
        {"".join(cards) if cards else "<p>No images on this page.</p>"}
      </section>
    </form>
  </div>
  <script>
    function toggleAll(value) {{
      document.querySelectorAll('input[type="checkbox"][name="image_id"]').forEach((el) => {{
        el.checked = value;
      }});
    }}
  </script>
</body>
</html>"""


def run_review_server(
    *,
    settings: Settings,
    storage: Storage,
    host: str,
    port: int,
    per_page: int = DEFAULT_PER_PAGE,
    oldest_first: bool = False,
    create_backup: bool = True,
) -> None:
    storage.initialize()
    if create_backup:
        backup_path = storage.create_backup()
        print(f"DB backup created: {backup_path}")

    class ReviewHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in {"/", "/gallery"}:
                self._serve_gallery(parsed)
                return
            if parsed.path.startswith("/image/"):
                self._serve_image(parsed.path)
                return
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path != "/delete":
                self.send_error(HTTPStatus.NOT_FOUND, "Not found")
                return

            content_length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(content_length).decode("utf-8", errors="replace")
            form = parse_qs(body, keep_blank_values=False)

            image_ids: list[int] = []
            for raw_id in form.get("image_id", []):
                try:
                    image_ids.append(int(raw_id))
                except ValueError:
                    continue
            image_ids = sorted(set(image_ids))

            page = _parse_int((form.get("page") or [None])[0], 1)
            local_per_page = _parse_int((form.get("per_page") or [None])[0], per_page)
            local_oldest_first = (form.get("oldest_first") or ["0"])[0] == "1"

            deleted = storage.delete_images(image_ids)
            if not image_ids:
                message = "No images selected."
            elif deleted == 0:
                message = "No records were deleted (already removed or invalid IDs)."
            else:
                message = f"Deleted {deleted} DB records."

            query = urlencode(
                {
                    "page": page,
                    "per_page": local_per_page,
                    "oldest_first": "1" if local_oldest_first else "0",
                    "msg": message,
                }
            )
            self._redirect(f"/?{query}")

        def _serve_gallery(self, parsed_url) -> None:
            params = parse_qs(parsed_url.query, keep_blank_values=False)
            page = _parse_int((params.get("page") or [None])[0], 1)
            local_per_page = _parse_int((params.get("per_page") or [None])[0], per_page)
            local_oldest_first = (
                params.get("oldest_first") or ["1" if oldest_first else "0"]
            )[0] == "1"
            message = (params.get("msg") or [""])[0]

            rows = storage.fetch_images(
                page=page,
                per_page=local_per_page,
                oldest_first=local_oldest_first,
            )
            body = _build_html(
                settings=settings,
                rows=rows,
                total_count=storage.count_images(),
                page=page,
                per_page=local_per_page,
                oldest_first=local_oldest_first,
                message=message,
            ).encode("utf-8")

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _serve_image(self, path: str) -> None:
            raw = path.removeprefix("/image/")
            try:
                image_id = int(raw)
            except ValueError:
                self.send_error(HTTPStatus.BAD_REQUEST, "Invalid image ID")
                return

            file_path = storage.fetch_image_file_path(image_id)
            if not file_path:
                self.send_error(HTTPStatus.NOT_FOUND, "Image not found in DB")
                return

            disk_path = _safe_disk_path(settings.project_root, file_path)
            if not disk_path or not disk_path.exists():
                self.send_error(HTTPStatus.NOT_FOUND, "Image file missing")
                return

            content = disk_path.read_bytes()
            mime, _ = mimetypes.guess_type(disk_path.name)
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)

        def _redirect(self, location: str) -> None:
            self.send_response(HTTPStatus.SEE_OTHER)
            self.send_header("Location", quote(location, safe="/?&=,:+-_.%"))
            self.end_headers()

    server = ThreadingHTTPServer((host, port), ReviewHandler)
    display_host = host if host != "0.0.0.0" else "localhost"
    print("Review web app running.")
    print(f"Open: http://{display_host}:{port}")
    print("Stop with Ctrl+C.")
    server.serve_forever()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run online image review website.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8000, help="Port (default: 8000).")
    parser.add_argument(
        "--per-page",
        type=int,
        default=DEFAULT_PER_PAGE,
        help=f"Images per page (default: {DEFAULT_PER_PAGE}).",
    )
    parser.add_argument(
        "--oldest-first",
        action="store_true",
        help="Sort from oldest to newest. Default is newest first.",
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Skip creating a DB backup at startup.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = load_settings(require_bot_token=False)
    storage = Storage(settings.db_path, settings.schema_path)
    run_review_server(
        settings=settings,
        storage=storage,
        host=args.host,
        port=args.port,
        per_page=args.per_page,
        oldest_first=args.oldest_first,
        create_backup=not args.no_backup,
    )


if __name__ == "__main__":
    main()
