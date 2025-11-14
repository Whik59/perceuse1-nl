#!/usr/bin/env python3
"""
Utility script to strip legacy `publish` / `publishAt` fields from all data files.

Run:
  python scripts/remove_publish_flags.py
"""

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
CATEGORIES_FILE = DATA_DIR / "categories.json"
PRODUCTS_DIR = DATA_DIR / "products"


def clean_dict(entry: dict) -> bool:
    """Remove publish-related fields. Returns True if modified."""
    modified = False
    if "publish" in entry:
        entry.pop("publish", None)
        modified = True
    if "publishAt" in entry:
        entry.pop("publishAt", None)
        modified = True
    return modified


def clean_categories() -> bool:
    if not CATEGORIES_FILE.exists():
        return False

    with CATEGORIES_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)

    modified = False
    for category in data:
        if not isinstance(category, dict):
            continue
        if clean_dict(category):
            modified = True
        subcategories = category.get("subcategories") or []
        for sub in subcategories:
            if isinstance(sub, dict) and clean_dict(sub):
                modified = True

    if modified:
        with CATEGORIES_FILE.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    return modified


def clean_products() -> int:
    if not PRODUCTS_DIR.exists():
        return 0

    files_modified = 0
    for path in PRODUCTS_DIR.rglob("*.json"):
        with path.open("r", encoding="utf-8") as f:
            product = json.load(f)

        if not isinstance(product, dict):
            continue

        if clean_dict(product):
            with path.open("w", encoding="utf-8") as f:
                json.dump(product, f, ensure_ascii=False, indent=2)
            files_modified += 1

    return files_modified


def main():
    cats_changed = clean_categories()
    products_changed = clean_products()

    print("Categories updated:", cats_changed)
    print("Product files updated:", products_changed)


if __name__ == "__main__":
    main()

