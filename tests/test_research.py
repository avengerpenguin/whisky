"""Offline tests for generation.research (no LLM calls)."""

import pytest
from pydantic import ValidationError

from generation.research import (
    VOCABULARY, Article, article_from_content, buy_links, format_buy_links,
    parse_buy_links, parse_research, pick_image, render,
)

AFFILIATE_MOM = "https://go.adt253.net/t/t?a=2039534582&as=2141145750&t=2&tk=1&cupa_sku=103339&fid=3231&url=https://www.masterofmalt.com/whiskies/benriach/benriach-the-smoky-twelve-whisky/?&countryCodeShort=GB&currencyCode=GBP&sku=103339"

RESEARCH = """\
Title: Benriach The Smoky Twelve Single Malt Whisky
Distillery: Benriach
Size: 70cl
Match_key: benriach|700|n12 smoky
GTINs: 5056552430302
Listed_as:
  - Benriach The Smoky Twelve
  - Benriach The Smoky Twelve 70cl
Buy_options:
  - Buy_retailer: Hard to Find Whisky
    Buy_url: https://go.adt242.com/t/t?a=1&url=https://www.htfw.com/x
    Image_url: https://www.htfw.com/x.jpg
  - Buy_retailer: Master of Malt
    Buy_url: https://go.adt253.net/t/t?a=2&url=https://www.masterofmalt.com/whiskies/benriach/smoky/
    Image_url: https://images.masterofmalt.com/smoky.jpg

## URL: https://www.benriach.com/

Some text.
"""


def article(**overrides):
    data = dict(
        name="Benriach The Smoky Twelve", distillery="Benriach",
        country="Scotland", style="Single malt", region="Speyside",
        age=12, abv=46, maturation="Bourbon, sherry and Marsala casks",
        summary="A smoky Speyside malt.", description="A 12-year-old malt.",
        nose={"prose": "Charred [orange]({tag}orange) peel."},
        taste={"prose": "[Peat]({tag}peat smoke) and [clove]({tag}clove)."},
        finish={"prose": "[Black pepper]({tag}black pepper) lingers."},
        flavour_profile="Built on [orange]({tag}orange) and [clove]({tag}clove).",
        who_it_may_suit="Drinkers wanting gentle smoke.",
        discovery_tags=["smoky"],
    )
    data.update(overrides)
    return Article.model_validate(data)


def test_vocabulary_parsed_from_table():
    assert "dried fruit" in VOCABULARY and "wood smoke" in VOCABULARY
    assert "Canonical term" not in VOCABULARY


def test_parse_research_header_and_body():
    header, body = parse_research(RESEARCH)
    assert header["Size"] == "70cl"
    assert header["Listed_as"] == ["Benriach The Smoky Twelve", "Benriach The Smoky Twelve 70cl"]
    assert [o["Buy_retailer"] for o in header["Buy_options"]] == ["Hard to Find Whisky", "Master of Malt"]
    assert header["Buy_options"][1]["Image_url"] == "https://images.masterofmalt.com/smoky.jpg"
    assert body.startswith("## URL: https://www.benriach.com/")


def test_buy_links_keep_every_affiliate_listing_in_order():
    header, _ = parse_research(RESEARCH)
    assert buy_links(header["Buy_options"]) == [
        ("Hard to Find Whisky", "https://go.adt242.com/t/t?a=1&url=https://www.htfw.com/x"),
        ("Master of Malt", "https://go.adt253.net/t/t?a=2&url=https://www.masterofmalt.com/whiskies/benriach/smoky/"),
    ]


def test_buy_links_drop_empty_duplicate_and_unsafe_entries():
    options = [
        {"Buy_retailer": "", "Buy_url": "https://a/x"},
        {"Buy_retailer": "Shop", "Buy_url": "not a url"},
        {"Buy_retailer": "Shop", "Buy_url": "https://a/x"},
        {"Buy_retailer": "Shop", "Buy_url": "https://a/x"},
    ]
    assert buy_links(options) == [("Shop", "https://a/x")]


def test_pick_image_is_one_of_the_listed_images():
    options = [
        {"Buy_retailer": "A", "Image_url": "https://img/a.jpg"},
        {"Buy_retailer": "B", "Image_url": " https://img/b.jpg "},
        {"Buy_retailer": "C"},
        {"Buy_retailer": "D", "Image_url": "https://img/a.jpg"},
    ]
    assert pick_image(options, choose=lambda images: images[0]) == "https://img/a.jpg"
    assert pick_image(options) in {"https://img/a.jpg", "https://img/b.jpg"}
    assert pick_image([{"Buy_retailer": "C"}]) == ""


def test_buy_links_refuse_separator_characters():
    with pytest.raises(ValueError):
        buy_links([{"Buy_retailer": "Shop", "Buy_url": "https://a/x;y"}])


def test_buy_links_round_trip_through_metadata():
    links = [("Master of Malt", AFFILIATE_MOM), ("Loch Fyne Whiskies", "https://to.x/t?a=1&url=https://l/y")]
    assert parse_buy_links(format_buy_links(links)) == links
    assert parse_buy_links("") == []


def test_render_matches_site_format():
    header, _ = parse_research(RESEARCH)
    text = render(article(), header)
    assert "Tags: [[Scotch]], [[Single malt]], [[Speyside]], [[Benriach]]" in text
    assert "Style: Single malt whisky" in text
    assert "Flavour_taste: peat smoke; clove" in text
    assert "Buy_links: Hard to Find Whisky | https://go.adt242.com/t/t?a=1&url=https://www.htfw.com/x; Master of Malt | https://go.adt253.net/t/t?a=2" in text
    assert "Buy_url:" not in text and "Buy_retailer:" not in text
    image = [line for line in text.splitlines() if line.startswith("Image_url: ")]
    assert len(image) == 1
    assert image[0].removeprefix("Image_url: ") in {
        "https://www.htfw.com/x.jpg", "https://images.masterofmalt.com/smoky.jpg"}
    for heading in ("## Nose", "## Taste", "## Finish", "## Flavour profile", "<!-- PELICAN_END_SUMMARY -->"):
        assert heading in text


@pytest.mark.parametrize("overrides", [
    {"region": None},                                    # Scotch needs a region
    {"country": "Japan"},                                # region only for Scotland
    {"nose": {"prose": "Lots of [smoke]({tag}smoke)."}}, # outside vocabulary
    {"nose": {"prose": "No links at all."}},
    {"flavour_profile": "[Honey]({tag}honey)."},         # not declared by a stage
    {"summary": "Has a [honey]({tag}honey) link."},
    {"style": "Single Malt Scotch"},                     # not a schema literal
    {"discovery_tags": []},
])
def test_schema_rejects_bad_articles(overrides):
    with pytest.raises(ValidationError):
        article(**overrides)


def test_article_from_text_json_is_still_validated():
    good = article().model_dump_json()
    assert article_from_content(f"Here you go:\n```json\n{good}\n```").name == "Benriach The Smoky Twelve"
    with pytest.raises(ValidationError):
        article_from_content('{"name": "x"}')
    with pytest.raises(RuntimeError):
        article_from_content("no json here")
