from __future__ import annotations

import argparse

from .config import load_settings
from .storage import Storage


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Emergency reset: delete DB and all stored images."
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Required flag to execute deletion.",
    )
    parser.add_argument(
        "--recreate-db",
        action="store_true",
        help="Recreate an empty SQLite DB with schema after reset.",
    )
    return parser.parse_args()


def run_reset(*, confirm: bool, recreate_db: bool) -> None:
    settings = load_settings(require_bot_token=False)
    storage = Storage(settings.db_path, settings.schema_path)

    if not confirm:
        print("Refusing to run without --yes.")
        print("This will permanently delete:")
        print(f"- {settings.db_path}")
        print(f"- {settings.images_dir}")
        print("Example: python scripts/reset_storage.py --yes --recreate-db")
        return

    storage.reset_storage(images_dir=settings.images_dir, delete_images=True)
    print("Emergency reset complete. DB and images were deleted.")

    if recreate_db:
        storage.initialize()
        print(f"Recreated empty DB at: {settings.db_path}")


def main() -> None:
    args = parse_args()
    run_reset(confirm=args.yes, recreate_db=args.recreate_db)


if __name__ == "__main__":
    main()
