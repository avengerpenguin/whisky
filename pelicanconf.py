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

STATIC_PATHS = ["../extra"]
EXTRA_PATH_METADATA = {
    "../extra/android-chrome-144x144.png": {"path": "android-chrome-144x144.png"},
    "../extra/apple-touch-icon.png": {"path": "apple-touch-icon.png"},
    "../extra/favicon-16x16.png": {"path": "favicon-16x16.png"},
    "../extra/favicon-32x32.png": {"path": "favicon-32x32.png"},
    "../extra/logo.svg": {"path": "logo.svg"},
    "../extra/safari-pinned-tab.svg": {"path": "safari-pinned-tab.svg"},
    "../extra/site.webmanifest": {"path": "site.webmanifest"},
}
MASK_ICON_COLOR = "#9a5b13"
TILE_COLOR = "#17120e"
THEME_COLOR = "#f8f3ea"
THEME_COLOR_DARK = "#17120e"
