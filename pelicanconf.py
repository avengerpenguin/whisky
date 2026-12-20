import sys
from pathlib import Path

from voltaire.pelican import *

# Pelican loads this file from its console-script directory, so the repository
# root (buy_links.py and the local plugins) is not importable without this.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from buy_links import AFFILIATE_HOSTS, logo_static_metadata  # noqa: E402

SITENAME = "Whisky Ninja"
AUTHOR = "Ross Fenning"

PICO_THEME = "amber"

PLUGINS += ["voltaire.search", "flavour_discovery", "buyer_taxonomy", "tag_pages", "redirects", "buy_links"]

# Review filenames are generated from a product match key, so the editorial
# Title is the only stable source for the page heading and its URL.
SLUGIFY_SOURCE = "title"

# Buy links are Adtraction tracking URLs; tag their clicks in GA4.
AFFILIATE_RULES = [{"domain": host, "network": "adtraction"} for host in AFFILIATE_HOSTS]
THEME_TEMPLATES_OVERRIDES = ["templates"]
TEMPLATE_PAGES = {
    "search.html": "search/index.html",
}

PATH = "Whisky"
PAGE_PATHS = ["."]
ARTICLE_PATHS = []

TAG_URL = '{slug}/'
TAG_SAVE_AS = '{slug}/index.html'
TAGS_SAVE_AS = ""
CATEGORIES_SAVE_AS = ""
AUTHORS_SAVE_AS = ""
ARCHIVES_SAVE_AS = ""

MENUITEMS_START = (
    ("Search", "/search/"),
)

STATIC_PATHS = ["../extra", "../static/css/style.css", "../static/logos"]

EXTRA_DIR = Path(__file__).parent / "extra"
EXTRA_PATH_METADATA = {
    "../static/css/style.css": {"path": "static/css/style.css"},
    **logo_static_metadata(),
    **{
        f"../extra/{f.name}": {"path": f.name}
        for f in EXTRA_DIR.iterdir()
        if f.is_file()
    },
}

MASK_ICON_COLOR = "#9a5b13"
TILE_COLOR = "#17120e"
THEME_COLOR = "#f8f3ea"
THEME_COLOR_DARK = "#17120e"
