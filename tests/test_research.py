"""Offline tests for generation.research (no LLM calls)."""

import pytest
from pydantic import ValidationError

from generation.research import (
    VOCABULARY, Article, article_from_content, buy_links, format_buy_links,
    describe_problems, feedback, page_title, record_candidates, repair_native_json, parse_buy_links, parse_research, pick_image, render,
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


def test_buy_links_one_per_retailer_preferring_the_plain_bottle():
    options = [
        {"Buy_retailer": "HTFW", "Buy_url": "https://go.adt242.com/t?url=https://htfw.com/x-includes-branded-glass"},
        {"Buy_retailer": "LFW", "Buy_url": "https://to.lfw.com/t?url=https://lfw.com/x"},
        {"Buy_retailer": "HTFW", "Buy_url": "https://go.adt242.com/t?url=https://htfw.com/x"},
    ]
    assert buy_links(options) == [
        ("HTFW", "https://go.adt242.com/t?url=https://htfw.com/x"),
        ("LFW", "https://to.lfw.com/t?url=https://lfw.com/x"),
    ]


def test_page_title_adds_the_style_for_a_stable_url():
    assert page_title(article()) == "Benriach The Smoky Twelve Single Malt Whisky"
    assert page_title(article(name="Benriach Smoky Whisky")) == "Benriach Smoky Whisky"
    bourbon = dict(country="United States", style="Bourbon", region=None)
    assert page_title(article(name="1792 Small Batch Kentucky Straight Bourbon", **bourbon)) == \
        "1792 Small Batch Kentucky Straight Bourbon Whiskey"
    assert page_title(article(name="Rittenhouse Single Malt", **{**bourbon, "style": "Single malt"})) == \
        "Rittenhouse Single Malt Whiskey"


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
    assert text.startswith("Title: Benriach The Smoky Twelve Single Malt Whisky\n")
    assert "Age: 12 years" in text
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


def test_links_from_text_reply():
    from generation.links import links_from_text
    reply = "Here are pages:\n1. https://a.com/x.\n- **https://b.com/y?z=1**\n(https://a.com/x)"
    assert links_from_text(reply).urls == ["https://a.com/x", "https://b.com/y?z=1"]
    assert links_from_text("No luck, sorry.") is None


def test_name_may_hold_a_hash_but_distillery_may_not():
    assert article(name="Glen Ord 9 Year Old - 100 Proof Edition #66").name.endswith("#66")
    with pytest.raises(ValidationError):
        article(name="Glen [Ord]")
    with pytest.raises(ValidationError):
        article(distillery="Glen #Ord")


def test_native_tool_call_syntax_is_repaired():
    good = article(summary='A "quoted", {braced} summary: yes.')
    native = ('{' + ",".join(
        f'{key}:' + _native(value) for key, value in good.model_dump().items()) + '}')
    assert article_from_content(native) == good
    assert repair_native_json('{"a": 1}') == '{"a": 1}'


def _native(value):
    if isinstance(value, dict):
        return "{" + ",".join(f"{k}:{_native(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ",".join(_native(v) for v in value) + "]"
    if isinstance(value, str):
        return f'<|"|>{value}<|"|>'
    return "null" if value is None else str(value).lower()


def test_unknown_flavour_links_become_plain_words_and_are_remembered(tmp_path):
    from generation import research
    research.unknown_terms.clear()
    made = article(
        finish={"prose": "A long finish with hints of [spice]({tag}spice) and [oak]({tag}oak)."},
        flavour_profile="Mostly [oak]({tag}oak) and [spice]({tag}spice).",
    )
    assert made.finish.prose == "A long finish with hints of spice and [oak]({tag}oak)."
    assert made.finish.terms == ["oak"]
    assert "({tag}spice)" not in made.flavour_profile
    assert research.unknown_terms.count("spice") == 2
    file = tmp_path / "candidates.tsv"
    assert record_candidates(research.unknown_terms, "Glen X", file) == 1
    assert file.read_text() == "spice\tGlen X\n"
    research.unknown_terms.clear()


def test_stage_with_only_unknown_links_is_still_rejected():
    with pytest.raises(ValidationError):
        article(finish={"prose": "Just [spice]({tag}spice)."})


def test_validation_errors_are_described_without_boilerplate():
    with pytest.raises(ValidationError) as caught:
        article(finish={"prose": "The finish is medium length, spicy and sweet."}, abv=None, age=None)
    text = describe_problems(caught.value)
    assert text.startswith("- finish.prose: needs at least one")
    assert "you wrote: 'The finish is medium length" in text
    assert "errors.pydantic.dev" not in text and "Value error" not in text


def test_feedback_answers_a_tool_call_with_a_tool_message():
    from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
    raw = AIMessage(content="", tool_calls=[{"name": "Article", "args": {}, "id": "call_1"}])
    messages = feedback(raw, "- name: bad")
    assert messages[0] is raw
    assert isinstance(messages[1], ToolMessage) and messages[1].tool_call_id == "call_1"
    assert "- name: bad" in messages[1].content
    assert isinstance(messages[2], HumanMessage)


def test_feedback_echoes_a_text_answer_before_the_correction():
    from langchain_core.messages import AIMessage, HumanMessage
    messages = feedback(AIMessage(content="{abv:57.1}"), "- name: bad")
    assert isinstance(messages[0], AIMessage) and messages[0].content == "{abv:57.1}"
    assert isinstance(messages[1], HumanMessage) and "- name: bad" in messages[1].content
    assert len(feedback(None, "- x")) == 1


def test_build_retries_with_the_error_shown_to_the_model(monkeypatch):
    import asyncio
    from langchain_core.messages import AIMessage
    from generation import research

    bad = article().model_dump()
    bad["finish"] = {"prose": "The finish is medium length, spicy and sweet."}
    import json
    seen = []

    class Fake:
        def with_structured_output(self, *args, **kwargs):
            return self

        async def ainvoke(self, messages):
            seen.append(list(messages))
            if len(seen) == 1:  # the model answers in prose JSON with no flavour link
                return {"parsing_error": None, "parsed": None, "raw": AIMessage(content=json.dumps(bad))}
            return {"parsing_error": None, "parsed": article(), "raw": AIMessage(content="")}

    monkeypatch.setattr(research, "model", lambda: Fake())
    text = asyncio.run(research.Researcher().build(RESEARCH))
    assert text.startswith("Title: Benriach The Smoky Twelve Single Malt Whisky")
    assert len(seen) == 2
    retry = [m.content for m in seen[1][2:]]
    assert json.dumps(bad) in retry[0]                       # it sees its own answer
    assert "- finish.prose: needs at least one" in retry[1]  # and a readable reason


def test_bare_keys_with_ordinary_quotes_are_repaired():
    good = article(summary='Says "key: value", {x: 1} inside.')
    data = good.model_dump_json()
    import json as _json
    bare = "{" + ",".join(f"{k}:{_json.dumps(v)}" for k, v in _json.loads(data).items()) + "}"
    assert article_from_content(bare) == good


def test_stage_may_be_given_as_bare_prose():
    made = article(nose="Soft [vanilla]({tag}vanilla) and [orange]({tag}orange).")
    assert made.nose.terms == ["vanilla", "orange"]


def test_stray_flavour_words_are_dropped_from_discovery_tags():
    assert article(discovery_tags=["Fruity", "sweet", "tropical fruit", "fruity"]).discovery_tags == ["fruity", "sweet"]
    with pytest.raises(ValidationError):
        article(discovery_tags=["tropical fruit"])


def test_missing_field_is_described_without_echoing_the_answer():
    from generation.research import describe_problems
    data = article().model_dump()
    del data["description"]
    with pytest.raises(ValidationError) as caught:
        type(article()).model_validate(data)
    assert describe_problems(caught.value) == "- description: Field required"
