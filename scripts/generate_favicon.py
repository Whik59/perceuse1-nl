#!/usr/bin/env python3
"""
Generate favicon.ico automatically from the main logo asset.

Usage:
    python scripts/generate_favicon.py --source public/logo.png --output public/favicon.ico

Requires Pillow (install via: pip install Pillow)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError as exc:
    print("❌ Pillow is required. Install it with: pip install Pillow")
    raise exc


def make_square(image: Image.Image, background=(255, 255, 255, 0)) -> Image.Image:
    """Pad image to a square canvas using transparent background by default."""
    if image.width == image.height:
        return image

    size = max(image.width, image.height)
    square = Image.new("RGBA", (size, size), background)
    offset = ((size - image.width) // 2, (size - image.height) // 2)
    square.paste(image, offset)
    return square


def generate_favicon(source: Path, output: Path, sizes: list[int]) -> None:
    """Create a multi-resolution favicon from the source image."""
    with Image.open(source) as img:
        img = img.convert("RGBA")
        img = make_square(img)
        largest = max(sizes)
        base = img.resize((largest, largest), Image.LANCZOS)
        output.parent.mkdir(parents=True, exist_ok=True)
        base.save(output, format="ICO", sizes=[(size, size) for size in sizes])


def parse_sizes(value: str) -> list[int]:
    """Parse comma-separated integer sizes."""
    try:
        sizes = [int(part.strip()) for part in value.split(",") if part.strip()]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Sizes must be integers separated by commas") from exc
    if not sizes:
        raise argparse.ArgumentTypeError("At least one size must be specified")
    return sizes


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate favicon.ico from a logo file")
    parser.add_argument("--source", "-s", type=Path, default=Path("public/logo.png"),
                        help="Path to the source logo (default: public/logo.png)")
    parser.add_argument("--output", "-o", type=Path, default=Path("public/favicon.ico"),
                        help="Destination favicon path (default: public/favicon.ico)")
    parser.add_argument("--sizes", type=parse_sizes, default=[16, 32, 48, 64, 128, 256],
                        help="Comma-separated list of icon sizes (default: 16,32,48,64,128,256)")
    args = parser.parse_args()

    if not args.source.exists():
        print(f"❌ Source logo not found: {args.source}")
        sys.exit(1)

    try:
        generate_favicon(args.source, args.output, args.sizes)
        print(f"✅ Generated favicon at {args.output.resolve()}")
    except Exception as exc:
        print(f"❌ Failed to generate favicon: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()

