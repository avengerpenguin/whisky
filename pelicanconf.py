from voltaire.pelican import *

SITENAME = "Whisky Ninja"
AUTHOR = "Ross Fenning"

PICO_THEME = "amber"

PLUGINS += ["voltaire.search", "flavour_discovery", "buyer_taxonomy"]
THEME_TEMPLATES_OVERRIDES = ["templates"]
TEMPLATE_PAGES = {
    "search.html": "search/index.html",
}

PATH = "Whisky"
PAGE_PATHS = ["."]
ARTICLE_PATHS = []

TAG_URL = '{slug}/'
TAG_SAVE_AS = '{slug}/index.html'

MENUITEMS_START = (
    ("Search", "/search/"),
)