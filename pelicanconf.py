from voltaire.pelican import *

SITENAME = "Whisky Ninja"
AUTHOR = "Ross Fenning"

PLUGINS += ["voltaire.search"]
TEMPLATE_PAGES = {
    "search.html": "search/index.html",
}

PATH = "Whisky"
PAGE_PATHS = ["."]
ARTICLE_PATHS = []
