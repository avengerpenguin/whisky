"""Shared Buy_links metadata format: one value holding every retailer link.

Format: "Retailer | URL; Retailer | URL". Used by the article generator, which
writes it, and by the Pelican plugins and templates, which read it.
"""

import re
from pathlib import Path
from urllib.parse import urlsplit

LINK_SEPARATOR = "; "
RETAILER_URL_SEPARATOR = " | "

# Retailer names the site shows. Anything else is displayed as given.
RETAILER_SLUGS = {
    "master of malt": "master-of-malt",
    "hard to find whisky": "hard-to-find-whisky",
    "loch fyne whiskies": "loch-fyne-whiskies",
    "the whisky shop": "the-whisky-shop",
}

# Adtraction tracking hosts seen in the retailer feeds. Buy links must use one,
# so every button is a tracked affiliate click (and GA4 tags it as such).
AFFILIATE_HOSTS = (
    "go.adt242.com",
    "go.adt253.net",
    "to.lochfynewhiskies.com",
    "to.whiskyshop.com",
)


def format_buy_links(links):
    """Single Buy_links metadata value: 'Retailer | URL; Retailer | URL'."""
    return LINK_SEPARATOR.join(f"{retailer}{RETAILER_URL_SEPARATOR}{url}" for retailer, url in links)


def parse_buy_links(value):
    """Inverse of format_buy_links; the empty string gives no links.

    Entries that are not 'Retailer | https://...' are skipped, so a hand-edited
    page can never put a non-http link on the site.
    """
    links = []
    for part in str(value or "").split(LINK_SEPARATOR.strip()):
        retailer, separator, url = part.partition(RETAILER_URL_SEPARATOR.strip())
        retailer, url = retailer.strip(), url.strip()
        if separator and retailer and url.startswith(("https://", "http://")) and not re.search(r"\s", url):
            links.append((retailer, url))
    return links


def buy_links_problems(value):
    """Reasons a Buy_links value is unsafe or malformed, for the editorial check."""
    parts = [part for part in str(value or "").split(LINK_SEPARATOR.strip()) if part.strip()]
    if len(parse_buy_links(value)) != len(parts):
        yield "Buy_links entries must be 'Retailer | https://...' separated by ';'"
    for retailer, url in parse_buy_links(value):
        link = urlsplit(url)
        if link.scheme != "https" or link.hostname not in AFFILIATE_HOSTS:
            yield f"Buy_links URL for {retailer} must be an https Adtraction link"


LOGO_DIR = Path(__file__).parent / "static" / "logos"


def buy_link_records(value, logo_dir=LOGO_DIR):
    """Template-ready records: name, url and a logo slug only if the file exists.

    A logo that is not on disk is left out, so no page links to a missing file.
    """
    records = []
    for retailer, url in parse_buy_links(value):
        slug = RETAILER_SLUGS.get(retailer.casefold(), "")
        if slug and not (Path(logo_dir) / f"{slug}.svg").is_file():
            slug = ""
        records.append({"retailer": retailer, "url": url, "slug": slug})
    return records


def logo_static_metadata(logo_dir=LOGO_DIR):
    """EXTRA_PATH_METADATA entries that publish each logo at static/logos/<name>."""
    if not Path(logo_dir).is_dir():
        return {}
    return {
        f"../static/logos/{f.name}": {"path": f"static/logos/{f.name}"}
        for f in sorted(Path(logo_dir).iterdir())
        if f.is_file() and f.suffix == ".svg"
    }


def _content_object_init(instance):
    records = buy_link_records(getattr(instance, "buy_links", ""))
    legacy = str(getattr(instance, "buy_url", "") or "").strip()
    if not records and legacy.startswith(("https://", "http://")):
        # Pages written before Buy_links existed keep their single button.
        retailer = str(getattr(instance, "buy_retailer", "") or "").strip() or "Master of Malt"
        records = [{"retailer": retailer, "url": legacy, "slug": ""}]
    if records:
        instance.buy_links_list = records


def register():
    """Pelican plugin: expose page.buy_links_list to templates."""
    from pelican import signals

    signals.content_object_init.connect(_content_object_init)
