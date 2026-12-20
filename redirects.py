"""Keep old review URLs working after a slug change.

The site moved from filename-derived slugs to Title-derived ones, and reviews
are being regenerated from the product pipeline. Any URL that used to exist
would otherwise 404. ``redirects.csv`` (written by generation.redirects and
generation.publish) records ``old-slug,new-slug`` pairs and this plugin writes
a small redirecting HTML page at each old address, following chains.

A redirect is only written when nothing else claims that address, so a real
page always wins. GitHub Pages cannot send a 301, so these pages use a
canonical link plus a meta refresh, which search engines treat as a redirect.
"""

from __future__ import annotations

import csv
import logging
from pathlib import Path

from pelican import signals
from pelican.generators import Generator

from tag_pages import _tags_for

logger = logging.getLogger(__name__)

REDIRECTS_FILE = "redirects.csv"

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Moved: {title}</title>
<link rel="canonical" href="{target}">
<meta name="robots" content="noindex, follow">
<meta http-equiv="refresh" content="0; url={target}">
</head>
<body>
<p>This page has moved to <a href="{target}">{title}</a>.</p>
</body>
</html>
"""


def load_redirects(path):
    """Return [(old slug, new slug)] from the CSV, ignoring blanks and comments."""
    file = Path(path)
    if not file.is_file():
        return []
    pairs = []
    for row in csv.reader(file.read_text(encoding="utf-8").splitlines()):
        if len(row) != 2:
            continue
        old, new = (value.strip().strip("/") for value in row)
        if old and new and not old.startswith("#") and old != new:
            pairs.append((old, new))
    return pairs


def resolve(old, mapping, live):
    """Follow old -> new -> newer until a live page is reached (None if never)."""
    seen = {old}
    current = mapping.get(old)
    while current is not None and current not in live:
        if current in seen:
            return None  # A loop in redirects.csv.
        seen.add(current)
        current = mapping.get(current)
    return live.get(current) if current is not None else None


class RedirectGenerator(Generator):
    """Write a redirecting page for each retired URL that is now unused."""

    def generate_context(self):
        pass

    def generate_output(self, writer):
        base = Path(self.settings.get("PATH", ".")).parent
        pairs = load_redirects(base / REDIRECTS_FILE)
        if not pairs:
            return

        pages = self.context.get("pages", [])
        by_url = {page.url.strip("/"): page for page in pages}
        taken = set(by_url)
        taken |= {tag["slug"] for tag in self.context.get("flavour_tags", [])}
        taken |= {category["slug"] for category in self.context.get("buyer_taxonomy", [])}
        taken |= {tag.slug for page in pages for tag, _ in _tags_for(page, self.settings)}

        siteurl = self.settings.get("SITEURL", "")
        mapping = dict(pairs)  # A later row for the same old slug wins.
        written = 0
        for old in mapping:
            if old in taken:
                continue  # A live page or tag page owns this address.
            target = resolve(old, mapping, by_url)
            if target is None:
                logger.warning("redirects: /%s/ leads to no live page", old)
                continue
            output = Path(self.output_path) / old / "index.html"
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(
                TEMPLATE.format(target=f"{siteurl}/{target.url}", title=target.title),
                encoding="utf-8",
            )
            written += 1
        logger.info("redirects: wrote %s redirecting pages", written)


def get_generators(_pelican):
    return RedirectGenerator


def register():
    signals.get_generators.connect(get_generators)
