#!/usr/bin/env python3
"""
Delete and recreate the top-level `data` and `out` directories,
as well as `public/api-data` and `public/data`.

Usage:
    python scripts/clear_data_out.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TARGET_DIRS = ["data", "out", "public/api-data", "public/data"]


def clear_directory(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def main() -> None:
    for relative in TARGET_DIRS:
        target_path = PROJECT_ROOT / relative
        clear_directory(target_path)
        print(f"Cleared {target_path}")


if __name__ == "__main__":
    main()

