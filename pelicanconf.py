from pathlib import Path
from voltaire.pelican import *

SITENAME = "Whisky Ninja"
AUTHOR = "Ross Fenning"

PICO_THEME = "amber"

PLUGINS += ["voltaire.search", "flavour_discovery", "buyer_taxonomy", "tag_pages"]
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

STATIC_PATHS = ["../extra", "../static/css/style.css"]

EXTRA_DIR = Path(__file__).parent / "extra"
EXTRA_PATH_METADATA = {
    "../static/css/style.css": {"path": "static/css/style.css"},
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
