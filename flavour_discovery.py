"""Generate flavour-led whisky discovery pages from review page metadata."""

from __future__ import annotations

import json
import re
from html import unescape
from collections import defaultdict
from pathlib import Path

from pelican import signals
from pelican.generators import Generator
from pelican.utils import slugify


# Discovery tags are an editorial vocabulary, deliberately separate from the
# broader whisky taxonomy in each review's ``Tags`` metadata field.
DISPLAY_NAMES = {
    "sweet": "Sweet",
    "smoky": "Smoky",
    "sherried": "Sherried",
    "fruity": "Fruity",
    "coastal": "Coastal",
}

# Short, unique editorial copy for each tag landing page. Unique intro text is
# what lets these pages rank as more than thin lists of links.
TAG_INTROS = {
    "sweet": "Honey, vanilla, toffee and soft orchard fruit: easy-going whiskies, often from ex-bourbon casks.",
    "smoky": "Peat smoke, bonfire, pepper and ash, from gentle wisps to full Islay intensity.",
    "sherried": "Dried fruit, oak, nuts and warm spice from sherry-seasoned casks.",
    "fruity": "Fresh apple and pear, citrus, tropical fruit and berries leading the way.",
    "coastal": "Sea salt, brine and iodine: whiskies that taste of where they were made.",
}


def _discovery_tags(page):
    """Return normalised controlled tags from a page's metadata."""
    value = getattr(page, "discovery_tags", "")
    if isinstance(value, (list, tuple, set)):
        values = value
    else:
        values = str(value).split(";")
    return sorted({slugify(value.strip()) for value in values if value.strip()})


def _plain_text(value):
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(value)))
    return unescape(text).replace("\xa0", " ").strip()


def _image_url(page):
    """Return the review's bottle image URL, accepting only http(s)."""
    url = str(getattr(page, "image_url", "") or "").strip()
    return url if url.startswith(("https://", "http://")) else ""


def _http_url(page, field):
    """Return an http(s) URL from page metadata, or an empty string."""
    url = str(getattr(page, field, "") or "").strip()
    return url if url.startswith(("https://", "http://")) else ""


def _review_record(page):
    """Return the intentionally small, public representation of a review."""
    return {
        "title": _plain_text(page.title),
        "url": page.url,
        "summary": _plain_text(getattr(page, "summary", "")),
        "image_url": _image_url(page),
        "image_alt": f"Bottle of {_plain_text(page.title)}",
        "buy_url": _http_url(page, "buy_url"),
        "buy_retailer": _plain_text(getattr(page, "buy_retailer", "")),
        "distillery": str(getattr(page, "distillery", "")),
        "region": str(getattr(page, "region", "")),
        "country": str(getattr(page, "country", "")),
        "style": str(getattr(page, "style", "")),
        "age_years": str(getattr(page, "age_years", "")),
        "abv": str(getattr(page, "abv", "")),
        "maturation": str(getattr(page, "maturation", "")),
        "flavour_nose": str(getattr(page, "flavour_nose", "")),
        "flavour_taste": str(getattr(page, "flavour_taste", "")),
        "flavour_finish": str(getattr(page, "flavour_finish", "")),
        "discovery_tags": _discovery_tags(page),
    }


def _build_catalogue(pages):
    """Group reviews by discovery tag and build the public catalogue."""
    reviews_by_tag = defaultdict(list)
    for page in pages:
        tags = _discovery_tags(page)
        if not tags:
            continue
        record = _review_record(page)
        for tag in tags:
            reviews_by_tag[tag].append(record)

    for reviews in reviews_by_tag.values():
        reviews.sort(key=lambda review: review["title"].casefold())

    tags = [
        {
            "slug": slug,
            "name": DISPLAY_NAMES.get(slug, slug.replace("-", " ").title()),
            "url": f"{slug}/",
            "count": len(reviews_by_tag[slug]),
            "intro": TAG_INTROS.get(slug, ""),
        }
        for slug in sorted(reviews_by_tag)
    ]
    # A review can appear under several tags; de-duplicate by URL.
    reviews = sorted(
        {review["url"]: review for group in reviews_by_tag.values() for review in group}.values(),
        key=lambda review: review["title"].casefold(),
    )
    return {"tags": tags, "reviews": reviews}, reviews_by_tag


def _add_flavour_context(generator):
    """Expose flavour tags to every template, including the home page."""
    catalogue, reviews_by_tag = _build_catalogue(generator.context.get("pages", []))
    generator.context["flavour_tags"] = catalogue["tags"]
    generator.context["flavour_catalogue"] = catalogue
    generator.context["flavour_reviews_by_tag"] = reviews_by_tag


def _structured_data(tag, reviews, siteurl):
    return {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": f"{tag['name']} whiskies",
        "description": tag["intro"],
        "url": f"{siteurl}/{tag['url']}",
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(reviews),
            "itemListElement": [
                {"@type": "ListItem", "position": i, "url": f"{siteurl}/{review['url']}", "name": review["title"]}
                for i, review in enumerate(reviews, start=1)
            ],
        },
    }


class FlavourDiscoveryGenerator(Generator):
    """Write one landing page per controlled flavour tag and a JSON catalogue."""

    def generate_context(self):
        # The catalogue is built on page_generator_finalized, once pages exist.
        pass

    def generate_output(self, writer):
        if "flavour_catalogue" not in self.context:
            _add_flavour_context(self)
        catalogue = self.context["flavour_catalogue"]
        reviews_by_tag = self.context["flavour_reviews_by_tag"]

        output_file = Path(self.output_path) / "flavours.json"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(json.dumps(catalogue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        siteurl = self.settings.get("SITEURL", "")
        template = self.get_template("flavour")
        for tag in catalogue["tags"]:
            reviews = reviews_by_tag[tag["slug"]]
            writer.write_file(
                f"{tag['slug']}/index.html",
                template,
                self.context,
                relative_urls=self.settings["RELATIVE_URLS"],
                flavour=tag,
                reviews=reviews,
                structured_data=_structured_data(tag, reviews, siteurl),
                url=tag["url"],
                page_name=tag["slug"],
            )


def get_generators(_pelican):
    return FlavourDiscoveryGenerator


def register():
    signals.get_generators.connect(get_generators)
    signals.page_generator_finalized.connect(_add_flavour_context)
