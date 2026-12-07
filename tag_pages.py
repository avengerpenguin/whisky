"""Write a /{slug}/ page for every tag and flavour note used on review pages.

Pelican's own tag pages are only built from articles, but this site publishes
its reviews as pages, so nothing would otherwise exist at TAG_SAVE_AS.
"""

from __future__ import annotations

import logging
from collections import defaultdict

from pelican import signals
from pelican.generators import Generator
from pelican.urlwrappers import Tag

from flavour_discovery import _review_record

logger = logging.getLogger(__name__)

NOTE_FIELDS = ("flavour_nose", "flavour_taste", "flavour_finish")


def _tags_for(page, settings):
    """Yield (Tag, is_note) for a page's Tags metadata and its flavour notes."""
    for tag in getattr(page, "tags", None) or []:
        yield tag, False
    for field in NOTE_FIELDS:
        for name in str(getattr(page, field, "") or "").split(";"):
            name = name.strip().lower()
            if name:
                yield Tag(name, settings), True


class TagPagesGenerator(Generator):
    def generate_context(self):
        pass

    def generate_output(self, writer):
        pages = self.context.get("pages", [])
        # Addresses already owned by another generator or by a review page.
        reserved = {t["slug"] for t in self.context.get("flavour_tags", [])}
        reserved |= {c["slug"] for c in self.context.get("buyer_taxonomy", [])}
        reserved |= {page.url.strip("/") for page in pages}

        tags, notes, reviews = {}, set(), defaultdict(dict)
        for page in pages:
            for tag, is_note in _tags_for(page, self.settings):
                tags.setdefault(tag.slug, tag)
                if is_note:
                    notes.add(tag.slug)
                reviews[tag.slug][page.url] = _review_record(page)

        template = self.get_template("tag")
        for slug, tag in sorted(tags.items()):
            if slug in reserved:
                logger.warning("tag_pages: skipping %r, /%s/ is already generated", tag.name, slug)
                continue
            records = sorted(reviews[slug].values(), key=lambda r: r["title"].casefold())
            writer.write_file(
                tag.save_as,
                template,
                self.context,
                relative_urls=self.settings["RELATIVE_URLS"],
                tag=tag,
                tag_name=str(tag.name).strip("[] "),
                is_note=slug in notes,
                reviews=records,
                url=tag.url,
                page_name=slug,
            )


def get_generators(_pelican):
    return TagPagesGenerator


def register():
    signals.get_generators.connect(get_generators)
