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

from buy_links import buy_link_records


# Discovery tags are an editorial vocabulary, deliberately separate from the
# broader whisky taxonomy in each review's ``Tags`` metadata field. This
# mapping defines both the allowed styles and their browsing order.
DISPLAY_NAMES = {
    "sweet": "Sweet",
    "fruity": "Fruity",
    "smoky": "Smoky",
    "sherried": "Sherried",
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
    slugs = {slugify(value.strip()) for value in values if value.strip()}
    return [slug for slug in DISPLAY_NAMES if slug in slugs]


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


def _buy_links(page):
    """Every retailer link for a review, with the legacy single link as a fallback."""
    links = [{"retailer": link["retailer"], "url": link["url"]}
             for link in buy_link_records(getattr(page, "buy_links", ""))]
    legacy = _http_url(page, "buy_url")
    if not links and legacy:
        links.append({"retailer": _plain_text(getattr(page, "buy_retailer", "")) or "Master of Malt", "url": legacy})
    return links


def _age_years(page):
    """Return the whole-number age statement ("12 years" -> "12"), or ""."""
    match = re.match(r"\s*(\d+)", str(getattr(page, "age", "") or ""))
    return match.group(1) if match else ""


def _review_record(page):
    """Return the intentionally small, public representation of a review."""
    return {
        "title": _plain_text(page.title),
        "url": page.url,
        "summary": _plain_text(getattr(page, "summary", "")),
        "image_url": _image_url(page),
        "image_alt": f"Bottle of {_plain_text(page.title)}",
        "buy_links": _buy_links(page),
        "region": str(getattr(page, "region", "")),
        "country": str(getattr(page, "country", "")),
        "style": str(getattr(page, "style", "")),
        "abv": str(getattr(page, "abv", "")),
        "age_years": _age_years(page),
        "flavour_nose": str(getattr(page, "flavour_nose", "")),
        "flavour_taste": str(getattr(page, "flavour_taste", "")),
        "flavour_finish": str(getattr(page, "flavour_finish", "")),
        "discovery_tags": _discovery_tags(page),
    }


def _build_catalogue(pages):
    """Group reviews by discovery tag and build the public catalogue."""
    reviews_by_tag = defaultdict(list)
    catalogue_reviews = {}
    for page in pages:
        # Keep retired-style-only reviews in the finder so their tasting notes
        # and type filters remain available even without a supported style.
        if not getattr(page, "discovery_tags", None):
            continue
        record = _review_record(page)
        catalogue_reviews[record["url"]] = record
        for tag in record["discovery_tags"]:
            reviews_by_tag[tag].append(record)

    for reviews in reviews_by_tag.values():
        reviews.sort(key=lambda review: review["title"].casefold())

    tags = [
        {
            "slug": slug,
            "name": DISPLAY_NAMES[slug],
            "url": f"{slug}/",
            "count": len(reviews_by_tag[slug]),
            "intro": TAG_INTROS[slug],
        }
        for slug in DISPLAY_NAMES if slug in reviews_by_tag
    ]
    reviews = sorted(catalogue_reviews.values(), key=lambda review: review["title"].casefold())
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
