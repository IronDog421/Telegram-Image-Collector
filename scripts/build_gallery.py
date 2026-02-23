#!/usr/bin/env python3
"""Run the online image review interface."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from telegram_image_collector.review_web import main


if __name__ == "__main__":
    main()
