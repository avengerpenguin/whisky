"""Generate buyer-oriented whisky category pages from review metadata.

This taxonomy is deliberately independent of the controlled sensory
``Discovery_tags`` vocabulary used by the flavour finder.
"""

from __future__ import annotations

import re
from html import unescape

from pelican import signals
from pelican.generators import Generator


CATEGORIES = (
    {
        "slug": "scotch",
        "name": "Scotch whisky",
        "intro": "Whisky reviews from Scotland, covering its distilleries, regions and whisky styles.",
        "matches": lambda page: _value(page, "country").casefold() == "scotland",
    },
    {
        "slug": "japanese",
        "name": "Japanese whisky",
        "intro": "Whisky reviews from Japan, including blends, single malts and other Japanese styles.",
        "matches": lambda page: _value(page, "country").casefold() == "japan",
    },
    {
        "slug": "irish",
        "name": "Irish whiskey",
        "intro": "Whiskey reviews from Ireland, including single pot still and other Irish styles.",
        "matches": lambda page: _value(page, "country").casefold() == "ireland",
    },
    {
        "slug": "single-malt",
        "name": "Single malt whisky",
        "intro": "Single malt whisky reviews from Scotland and beyond, spanning a range of distilleries and regions.",
        "matches": lambda page: "single malt" in _value(page, "style").casefold(),
    },
)


def _value(page, field):
    return str(getattr(page, field, "") or "").strip()


def _plain_text(value):
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", str(value)))
    return unescape(text).replace("\xa0", " ").strip()


def _image_url(page):
    url = _value(page, "image_url")
    return url if url.startswith(("https://", "http://")) else ""


def _review_record(page):
    return {
        "title": _plain_text(page.title),
        "url": page.url,
        "summary": _plain_text(getattr(page, "summary", "")),
        "image_url": _image_url(page),
        "image_alt": f"Bottle of {_plain_text(page.title)}",
        "region": _value(page, "region"),
        "country": _value(page, "country"),
        "style": _value(page, "style"),
        "age_years": _value(page, "age_years"),
        "abv": _value(page, "abv"),
        "flavour_taste": _value(page, "flavour_taste"),
    }


def _build_categories(pages):
    categories = []
    reviews_by_slug = {}
    for definition in CATEGORIES:
        reviews = sorted(
            (_review_record(page) for page in pages if definition["matches"](page)),
            key=lambda review: review["title"].casefold(),
        )
        category = {
            "slug": definition["slug"],
            "name": definition["name"],
            "intro": definition["intro"],
            "url": f"{definition['slug']}/",
            "count": len(reviews),
        }
        categories.append(category)
        reviews_by_slug[category["slug"]] = reviews
    return categories, reviews_by_slug


def _add_buyer_taxonomy_context(generator):
    categories, reviews_by_slug = _build_categories(generator.context.get("pages", []))
    categories_by_url = {}
    for slug, reviews in reviews_by_slug.items():
        for review in reviews:
            categories_by_url.setdefault(review["url"], []).append(slug)
    generator.context["buyer_taxonomy"] = categories
    generator.context["buyer_reviews_by_slug"] = reviews_by_slug
    # Lets the home page combine buyer categories with flavour filters.
    generator.context["buyer_categories_by_url"] = categories_by_url


def _structured_data(category, reviews, siteurl):
    return {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": category["name"],
        "description": category["intro"],
        "url": f"{siteurl}/{category['url']}",
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(reviews),
            "itemListElement": [
                {"@type": "ListItem", "position": index, "url": f"{siteurl}/{review['url']}", "name": review["title"]}
                for index, review in enumerate(reviews, start=1)
            ],
        },
    }


class BuyerTaxonomyGenerator(Generator):
    """Write the small, product- and origin-led buyer taxonomy."""

    def generate_context(self):
        pass

    def generate_output(self, writer):
        if "buyer_taxonomy" not in self.context:
            _add_buyer_taxonomy_context(self)
        template = self.get_template("buyer_taxonomy")
        siteurl = self.settings.get("SITEURL", "")
        for category in self.context["buyer_taxonomy"]:
            reviews = self.context["buyer_reviews_by_slug"][category["slug"]]
            writer.write_file(
                f"{category['slug']}/index.html",
                template,
                self.context,
                relative_urls=self.settings["RELATIVE_URLS"],
                category=category,
                reviews=reviews,
                structured_data=_structured_data(category, reviews, siteurl),
                url=category["url"],
                page_name=category["slug"],
            )


def get_generators(_pelican):
    return BuyerTaxonomyGenerator


def register():
    signals.get_generators.connect(get_generators)
    signals.page_generator_finalized.connect(_add_buyer_taxonomy_context)
