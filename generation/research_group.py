"""Fan in one bottle's retailer listings and research it into one markdown file.

Usage: python3 -m generation.research_group 01-Products/<match-key-slug>

Reads every <retailer>-<gtin>.json in that folder, asks the Researcher (links.py) for
URLs about the bottle, and prints one markdown document:
  - a header with the bottle and its buy options (retailer, buy URL, image URL)
  - a body with one "## URL" section per search result the LLM returned.

Rendering and loading do not import langchain, so they can be tested without it.
"""

import asyncio
import json
import sys
from html.parser import HTMLParser
from pathlib import Path

import requests

from .products import Product


def load_group(folder: Path) -> list[Product]:
    """Load every listing JSON in a product folder, sorted for stable output."""
    products = [Product(**json.loads(p.read_text())) for p in sorted(folder.glob("*.json"))]
    if not products:
        raise SystemExit(f"no product JSON in {folder}")
    return sorted(products, key=lambda p: (p.brand, p.gtin, p.name))


def representative(products: list[Product]) -> Product:
    """The listing sent to the researcher; the first one by retailer, stable."""
    return products[0]


def render_header(products: list[Product]) -> str:
    first = representative(products)
    titles = sorted({p.name for p in products})
    gtins = sorted({p.gtin for p in products if p.gtin})
    lines = [
        f"Title: {first.name}",
        f"Distillery: {first.distillery}",
        f"Size: {first.size}",
        f"Match_key: {first.match_key}",
        f"GTINs: {', '.join(gtins)}",
        "Listed_as:",
        *[f"  - {title}" for title in titles],
        "Buy_options:",
    ]
    for p in products:
        lines += [
            f"  - Buy_retailer: {p.brand}",
            f"    Buy_url: {p.buy_url}",
            f"    Image_url: {p.image_url}",
        ]
    return "\n".join(lines) + "\n"


BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-GB,en;q=0.9",
}


class _TextExtractor(HTMLParser):
    """Visible text from HTML, skipping script/style/nav chrome."""

    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form"}

    def __init__(self):
        super().__init__()
        self.depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.depth += 1

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if not self.depth and data.strip():
            self.parts.append(" ".join(data.split()))


def html_to_text(html: str) -> str:
    extractor = _TextExtractor()
    extractor.feed(html)
    return "\n".join(extractor.parts)


def fetch(url: str) -> str:
    """Page text for one search result; a failed fetch is recorded, not fatal."""
    try:
        response = requests.get(url, timeout=30, headers=BROWSER_HEADERS)
        response.raise_for_status()
    except requests.RequestException as error:
        return f"[fetch failed: {error}]"
    if "html" in response.headers.get("Content-Type", "html"):
        return html_to_text(response.text)
    return response.text


def render(products: list[Product], urls: list[str], fetcher=fetch) -> str:
    body = "\n".join(f"## URL: {url}\n\n{fetcher(url)}\n" for url in urls)
    return render_header(products) + "\n" + body


async def research(products: list[Product]) -> list[str]:
    from .links import Researcher  # imports langchain; only needed at run time

    web_links = await Researcher().build(representative(products))
    return web_links.urls


def main() -> None:
    folder = Path(sys.argv[1])
    products = load_group(folder)
    urls = asyncio.run(research(products))
    sys.stdout.write(render(products, urls))


if __name__ == "__main__":
    main()
