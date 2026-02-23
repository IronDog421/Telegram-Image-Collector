from __future__ import annotations

import argparse

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="telegram-image-collector",
        description="Telegram Image Collector command line interface.",
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("bot", help="Run Telegram bot.")

    review_parser = subparsers.add_parser("review", help="Run web review interface.")
    review_parser.add_argument("--host", default="127.0.0.1")
    review_parser.add_argument("--port", type=int, default=8000)
    review_parser.add_argument("--per-page", type=int, default=60)
    review_parser.add_argument("--oldest-first", action="store_true")
    review_parser.add_argument("--no-backup", action="store_true")

    reset_parser = subparsers.add_parser("reset", help="Emergency reset (DB + images).")
    reset_parser.add_argument("--yes", action="store_true")
    reset_parser.add_argument("--recreate-db", action="store_true")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    command = args.command or "bot"
    if command == "bot":
        from .bot import main as run_bot

        run_bot()
        return

    if command == "review":
        from .config import load_settings
        from .review_web import run_review_server
        from .storage import Storage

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
        return

    if command == "reset":
        from .admin import run_reset

        run_reset(confirm=args.yes, recreate_db=args.recreate_db)
        return

    parser.error(f"Unknown command: {command}")


if __name__ == "__main__":
    main()
