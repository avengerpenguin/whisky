"""Create unpublished research stubs from the Master of Malt product feed."""

import argparse
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from .buy_urls import feed_product_url


GOOGLE = "{http://base.google.com/ns/1.0}"
EXCLUDED = re.compile(
    r"\b(?:gift\s*(?:set|pack|box)|tasting\s*(?:set|pack)|"
    r"sample(?:s|r)?|dram(?:s)?|miniatures?|multipack|multi[- ]pack|"
    r"collection|bundle|selection|liqueur|cocktail|glass(?:es)?|"
    r"decanter|advent calendar|subscription|voucher)\b|"
    r"\b\d+\s*[x×]\s*\d+\s*(?:cl|ml|l)\b",
    re.IGNORECASE,
)


def field(item, name):
    return (item.findtext(name) or "").strip()


def eligible(item):
    title = field(item, "title")
    category = field(item, GOOGLE + "google_product_category")
    size = field(item, GOOGLE + "size")
    # Require an explicit whisky category and a single bottle-sized volume.
    volume = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(ml|cl|l)", size, re.I)
    if (not title or field(item, GOOGLE + "product_type").casefold() != "whiskies"
            or not category.lower().endswith("> whisky") or not volume):
        return False
    if EXCLUDED.search(title):
        return False
    amount = float(volume.group(1)) * {"ml": 1, "cl": 10, "l": 1000}[
        volume.group(2).lower()
    ]
    return 200 <= amount <= 5000


def metadata(value):
    return " ".join(value.split())


def safe_component(value):
    return bool(value and value not in (".", "..")
                and not re.search(r"[/\\\x00-\x1f\x7f]", value))


def organize_existing(destination):
    destination = Path(destination)
    moved = skipped = 0
    for path in destination.glob("*.md"):
        if path.is_symlink() or not path.is_file():
            skipped += 1
            continue
        brand = ""
        with path.open(encoding="utf-8") as source:
            for line in source:
                if not line.strip():
                    break
                if line.startswith("Feed_brand:"):
                    brand = line.partition(":")[2].strip()
                    break
        brand_dir = destination / brand
        if not safe_component(brand) or brand_dir.is_symlink():
            skipped += 1
            continue
        brand_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.link(path, brand_dir / path.name)
        except FileExistsError:
            skipped += 1
            continue
        path.unlink()
        moved += 1
    return moved, skipped


def import_feed(source, destination):
    destination = Path(destination)
    created = skipped = 0
    for _, item in ET.iterparse(source, events=("end",)):
        if item.tag != "item":
            continue
        sku = field(item, GOOGLE + "id")
        title = field(item, "title")
        brand = field(item, GOOGLE + "brand")
        if (not eligible(item) or not re.fullmatch(r"[0-9]+", sku)
                or not safe_component(title) or not safe_component(brand)
                or (destination / f"{title}.md").exists()):
            skipped += 1
            item.clear()
            continue
        brand_dir = destination / brand
        brand_dir.mkdir(parents=True, exist_ok=True)
        path = brand_dir / f"{title}.md"
        fields = [
            ("Title", title),
            ("Buy_retailer", "Master of Malt"),
            ("Buy_url", feed_product_url(field(item, "link"))),
            ("Image_url", field(item, GOOGLE + "image_link")),
            ("SKU", sku),
            ("Distillery", brand),
            ("Feed_gtin", field(item, GOOGLE + "gtin")),
            ("Feed_size", field(item, GOOGLE + "size")),
        ]
        content = "\n".join(f"{key}: {metadata(value)}" for key, value in fields if value)
        content += "\n\nResearch stub from the Master of Malt product feed; verify product identity and facts before publication.\n"
        try:
            with path.open("x", encoding="utf-8") as output:
                output.write(content)
            created += 1
        except FileExistsError:
            skipped += 1
        item.clear()
    return created, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed_url", nargs="?", help="Master of Malt XML feed URL")
    parser.add_argument("--output", default="Stubs", help="unpublished stub directory")
    parser.add_argument("--organize-existing", action="store_true",
                        help="move existing flat stubs into brand directories")
    args = parser.parse_args()
    if not args.feed_url and not args.organize_existing:
        parser.error("provide a feed URL or --organize-existing")
    try:
        if args.organize_existing:
            moved, skipped = organize_existing(args.output)
            print(f"Organized {moved} stubs; skipped {skipped} files.")
        if args.feed_url:
            with urllib.request.urlopen(args.feed_url, timeout=60) as feed:
                created, skipped = import_feed(feed, args.output)
            print(f"Created {created} stubs; skipped {skipped} items.")
    except (OSError, ET.ParseError) as error:
        print(f"Feed import failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
