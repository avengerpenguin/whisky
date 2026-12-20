"""Record old review URLs in redirects.csv so they keep working.

    python3 -m generation.redirects seed

Pages used to take their URL from the filename; they now take it from Title.
``seed`` adds an ``old-slug,new-slug`` row for every review in Whisky/ whose
two slugs differ. ``generation.publish`` adds rows as it retires old pages.
The ``redirects`` Pelican plugin turns each row into a redirecting page.

The file only ever grows: a URL that was once public should keep resolving.
"""

import csv
import io
import re
import sys
from pathlib import Path

from pelican.settings import DEFAULT_CONFIG
from pelican.utils import slugify

REDIRECTS_CSV = Path("redirects.csv")
CONTENT_DIR = Path("Whisky")
HEADER = "# old-slug,new-slug (see generation/redirects.py)"
METADATA_LINE = re.compile(r"^([A-Za-z][\w-]*):\s*(.*)$")


def slug(text: str) -> str:
    """The slug Pelican gives this text with the site's (default) settings."""
    return slugify(text, regex_subs=DEFAULT_CONFIG["SLUG_REGEX_SUBSTITUTIONS"])


def metadata(text: str) -> dict[str, str]:
    """Leading ``Key: value`` block of a Pelican Markdown file, keys lower-cased."""
    found = {}
    for line in text.lstrip("\ufeff").splitlines():
        match = METADATA_LINE.match(line)
        if not match:
            break
        found[match.group(1).lower()] = match.group(2).strip()
    return found


def built_title(text: str) -> str:
    """The Title as Pelican slugifies it.

    The build runs typogrify over titles first ("Y.A. #1" becomes
    "Y.A.&nbsp;#1", slugged "ya1"), so do the same here.
    """
    from smartypants import Attr
    from typogrify.filters import typogrify

    import smartypants
    smartypants.Attr.default = Attr.set1 | Attr.w  # Pelican's default dashes.
    return typogrify(text)


def title_slug(title: str) -> str:
    """The URL slug Pelican builds from a Title."""
    return slug(built_title(title))


def page_slugs(path: Path) -> tuple[str, str]:
    """(filename slug, title slug) for one source page."""
    meta = metadata(path.read_text(encoding="utf-8"))
    return slug(path.stem), title_slug(meta.get("title", ""))


def seed_pairs(content_dir: Path = CONTENT_DIR) -> list[tuple[str, str]]:
    """Filename-slug -> title-slug for every review whose URL changes."""
    pairs = []
    for path in sorted(content_dir.rglob("*.md")):
        if path.name.startswith("_"):
            continue  # Site pages set their own Save_as/URL.
        old, new = page_slugs(path)
        if old and new and old != new:
            pairs.append((old, new))
    return pairs


def read_pairs(path: Path = REDIRECTS_CSV) -> list[tuple[str, str]]:
    if not path.is_file():
        return []
    rows = csv.reader(line for line in path.read_text(encoding="utf-8").splitlines()
                      if line.strip() and not line.startswith("#"))
    return [(row[0].strip(), row[1].strip()) for row in rows if len(row) == 2]


def add_pairs(pairs, path: Path = REDIRECTS_CSV) -> int:
    """Append pairs not already recorded for that old slug; return how many were added.

    A later row for the same old slug wins in the plugin, so re-pointing a URL
    (an old page replaced by a generated one) is done by appending.
    """
    current = dict(read_pairs(path))
    new_rows = []
    for old, new in pairs:
        if old and new and old != new and current.get(old) != new:
            current[old] = new
            new_rows.append((old, new))
    if not new_rows:
        return 0
    buffer = io.StringIO()
    if not path.is_file():
        buffer.write(HEADER + "\n")
    csv.writer(buffer, lineterminator="\n").writerows(new_rows)
    with path.open("a", encoding="utf-8") as file:
        file.write(buffer.getvalue())
    return len(new_rows)


def main(argv):
    if argv != ["seed"]:
        sys.exit(__doc__)
    added = add_pairs(seed_pairs())
    print(f"redirects.csv: added {added} rows", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
