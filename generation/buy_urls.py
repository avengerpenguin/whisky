"""URL policy shared by the editorial check and review generation."""

import re
from urllib.parse import parse_qs, unquote, urlsplit


BUY_HOST = "www.masterofmalt.com"
BUY_PREFIX = f"https://{BUY_HOST}/"
UNSAFE_URL_CHARS = re.compile(r"[\s\x00-\x1f\x7f\\]")


def buy_url_problem(value):
    """Check format only; an editor must still verify the exact product."""
    if not value.startswith(BUY_PREFIX):
        return f"Buy_url must use {BUY_PREFIX} (no tracking links)"
    if UNSAFE_URL_CHARS.search(value):
        return "Buy_url is malformed"
    link = urlsplit(value)
    if link.scheme != "https" or link.netloc != BUY_HOST:
        return f"Buy_url must use {BUY_PREFIX} (no tracking links)"
    if any(key.startswith("amp;") for key in parse_qs(link.query, keep_blank_values=True)):
        return "Buy_url has HTML-escaped query separators"
    return None


def feed_product_url(value):
    """Return a direct product candidate, never a tracker or a followed redirect."""
    if value and buy_url_problem(value) is None:
        return value
    # Master of Malt's legacy XML <link> contains its product URL in the
    # Adtraction envelope. Keep only that destination, not outer parameters.
    if not value.startswith("https://go.adt253.net/t/t?") or UNSAFE_URL_CHARS.search(value):
        return ""
    wrapper = urlsplit(value)
    if wrapper.fragment:
        return ""
    destinations = []
    for parameter in wrapper.query.split("&"):
        key, _, target = parameter.partition("=")
        key = unquote(key)
        if key.startswith("amp;"):
            return ""
        if key == "url":
            # A literal nested URL may already contain percent escapes that
            # belong to the product path. Decode only a URL encoded as a whole.
            destinations.append(target if target.startswith(BUY_PREFIX) else unquote(target))
    if len(destinations) != 1:
        return ""
    destination = destinations[0].removesuffix("?")
    return destination if buy_url_problem(destination) is None else ""
