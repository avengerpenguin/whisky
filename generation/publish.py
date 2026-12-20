"""Publish one generated article into the site source, retiring what it replaces.

    python3 -m generation.publish <product-key> < 03-Articles/<product-key>.md > Whisky/reviews/<product-key>.md

The product key is the 01-Products folder, e.g. ``benriach/700-n12-smoky``.
Hand-written or older pages elsewhere in Whisky/ that describe the same bottle
(same match key) are deleted, and their URLs are added to redirects.csv so
links and search results land on the new page. Older pages with no generated
replacement are left alone, which lets the site move over one bottle at a time.
"""

import re
import sys
from pathlib import Path

from generation.products import match_key, product_dir
from generation.redirects import CONTENT_DIR, REDIRECTS_CSV, add_pairs, metadata, page_slugs, title_slug

REVIEWS_DIR = "reviews"  # Generated pages live in Whisky/reviews/<product-key>.md.
DEFAULT_SIZE = "70cl"  # Most legacy pages without a size are standard bottles.


def legacy_key(path: Path) -> str:
    """The product key a legacy page would have had, e.g. 'benriach/700-n12-smoky'."""
    meta = metadata(path.read_text(encoding="utf-8"))
    distillery = meta.get("distillery") or path.parent.name
    size = re.sub(r"\s+", "", meta.get("bottle_size") or meta.get("size") or DEFAULT_SIZE)
    return product_dir(match_key(distillery, meta.get("title", ""), size)).as_posix()


def legacy_pages(content_dir: Path = CONTENT_DIR):
    """Every review page not written by this step."""
    generated = content_dir / REVIEWS_DIR
    for path in sorted(content_dir.rglob("*.md")):
        if not path.name.startswith("_") and not path.is_relative_to(generated):
            yield path


def replaced_pages(key: str, content_dir: Path = CONTENT_DIR) -> list[Path]:
    return [path for path in legacy_pages(content_dir) if legacy_key(path) == key]


def publish(key: str, article: str, content_dir: Path = CONTENT_DIR,
            redirects: Path = REDIRECTS_CSV) -> str:
    """Retire legacy pages for ``key`` and return the article text to write.

    Raises if the article's URL would clash with an unrelated page, since
    Pelican would silently keep only one of them.
    """
    new = title_slug(metadata(article).get("title", ""))
    if not new:
        raise ValueError(f"{key}: article has no Title")
    replaced = replaced_pages(key, content_dir)
    target = content_dir / REVIEWS_DIR / f"{key}.md"
    for path in sorted(content_dir.rglob("*.md")):
        if path.name.startswith("_") or path in replaced or path == target:
            continue
        if new == page_slugs(path)[1]:
            raise ValueError(f"{key}: URL /{new}/ is already used by {path}")

    for path in replaced:
        olds = list(dict.fromkeys(page_slugs(path)))
        add_pairs([(old, new) for old in olds], redirects)
        path.unlink()
        print(f"{key}: replaced {path} ({', '.join(olds)} -> {new})", file=sys.stderr)
    return article


if __name__ == "__main__":
    print(publish(sys.argv[1], sys.stdin.read()), end="")
