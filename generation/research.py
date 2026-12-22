"""Write a whisky article from one 02-Research document.

The model only reads the research and fills a strict schema; buy links,
images and the article layout come from code. Any schema or editorial
problem raises, so make never keeps a bad article.

    python3 -m generation.research < 02-Research/<distillery>/<bottle>.md
"""

import asyncio
import json
import os
import random
import re
import sys
from pathlib import Path
from textwrap import dedent
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

from buy_links import LINK_SEPARATOR, RETAILER_URL_SEPARATOR, format_buy_links, parse_buy_links  # noqa: F401
from buyer_metadata import buyer_problems
from .links import local_host
from .schema import Builder

VOCABULARY_FILE = Path(__file__).parent.parent / "FLAVOUR_VOCABULARY.md"
# Long pages are mostly navigation; keep the prompt inside a small model's context.
MAX_RESEARCH_CHARS = 60_000
# Re-ask with the validation error, then fail: no article beats a bad one.
ATTEMPTS = 3

TAG_LINK = re.compile(r"\[([^\]]+)\]\(\{tag\}([^)]+)\)")
WIKILINK_CHARS = re.compile(r"[\[\]|#]")
TITLE_BANNED = re.compile(r"[\[\]|]")


def flavour_vocabulary(path=VOCABULARY_FILE):
    """Canonical terms from the first column of the vocabulary table."""
    terms = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) > 1 and cells[1].startswith("`"):
            terms.append(cells[0])
    return terms


VOCABULARY = flavour_vocabulary()

# Flavours the model tried to link that are not canonical. They are kept as plain
# words (not an error) and logged, so a recurring one can be promoted by hand.
CANDIDATES_FILE = Path(__file__).parent.parent / "vocabulary-candidates.tsv"
unknown_terms: list[str] = []


def demote_unknown_links(text):
    """Turn [word]({tag}term) into plain "word" when term is not canonical.

    Unknown terms are remembered in ``unknown_terms``. Linking an invented term
    would make a tag page nobody curated, and rejecting the whole article for
    one stray link wastes a 40s model call.
    """
    def demote(match):
        word, target = match.groups()
        if target in VOCABULARY:
            return match.group(0)
        unknown_terms.append(target.strip().casefold())
        return word

    return TAG_LINK.sub(demote, text)


def record_candidates(terms, article_name, path=None):
    """Append one "term<TAB>article" line per unknown term; returns how many."""
    path = path or CANDIDATES_FILE
    unique = list(dict.fromkeys(terms))
    if unique:
        with Path(path).open("a", encoding="utf-8") as file:
            file.writelines(f"{term}\t{article_name}\n" for term in unique)
    return len(unique)

Country = Literal[
    "Scotland", "Ireland", "Japan", "United States", "Canada", "England", "Wales",
    "India", "Taiwan", "Australia", "France", "Sweden", "Multinational",
]
Style = Literal[
    "Single malt", "Blended malt", "Blended", "Single grain", "Single pot still",
    "Bourbon", "Rye", "Wheat",
]
Region = Literal["Speyside", "Highland", "Lowland", "Islay", "Campbeltown"]
DiscoveryTag = Literal["sweet", "fruity", "smoky", "sherried", "coastal"]

STAGE_DESCRIPTION = (
    "Two or three sentences of original prose. Link each flavour from the vocabulary "
    "on its first mention as [word]({tag}term) where term is a canonical vocabulary term."
)


class Stage(BaseModel):
    prose: str = Field(description=STAGE_DESCRIPTION)

    @model_validator(mode="before")
    @classmethod
    def bare_prose(cls, value):
        # The model often writes "nose": "..." instead of "nose": {"prose": "..."};
        # the meaning is unambiguous, so accept it rather than spend a retry.
        return {"prose": value} if isinstance(value, str) else value

    @field_validator("prose")
    @classmethod
    def links_use_vocabulary(cls, prose):
        prose = demote_unknown_links(prose)
        if not TAG_LINK.search(prose):
            raise ValueError("needs at least one [word]({tag}term) flavour link from the vocabulary")
        return prose.strip()

    @property
    def terms(self):
        """Linked canonical terms in order, without repeats."""
        return list(dict.fromkeys(target for _, target in TAG_LINK.findall(self.prose)))


class Article(BaseModel):
    name: str = Field(description="Clean product name without size, ABV or retailer words, e.g. 'Benriach The Smoky Twelve'")
    distillery: str = Field(description="Distillery or producer that made the whisky")
    country: Country
    style: Style
    region: Region | None = Field(description="Scottish whisky region; null unless country is Scotland")
    age: int | None = Field(description="Age statement in years; null when there is none")
    abv: float | None = Field(description="Alcohol by volume percentage, e.g. 46; null if not stated")
    maturation: str | None = Field(description="Short factual cask/maturation summary from the producer, or null")
    summary: str = Field(description="One sentence under 30 words for listings")
    description: str = Field(description="Two or three factual sentences introducing the whisky, from the research only")
    nose: Stage
    taste: Stage
    finish: Stage
    flavour_profile: str = Field(description="One sentence linking the principal flavours as [word]({tag}term)")
    who_it_may_suit: str = Field(description="One sentence on the kind of drinker who may enjoy it")
    discovery_tags: list[DiscoveryTag] = Field(min_length=1, max_length=3)

    @field_validator("discovery_tags", mode="before")
    @classmethod
    def known_discovery_tags(cls, value):
        # The model sometimes adds flavour terms ("tropical fruit") here. Drop
        # anything that is not a style, so a stray extra does not cost a retry;
        # min_length still rejects a list with no real style in it.
        if not isinstance(value, list):
            return value
        allowed = DiscoveryTag.__args__
        tags = [str(tag).strip().casefold() for tag in value]
        return list(dict.fromkeys(tag for tag in tags if tag in allowed))[:3]

    @field_validator("name", "distillery")
    @classmethod
    def plain_text(cls, value, info):
        # The distillery becomes a [[wikilink]], so it cannot hold "#". The name
        # is only the page Title, where "Edition #66" is ordinary.
        banned = WIKILINK_CHARS if info.field_name == "distillery" else TITLE_BANNED
        if banned.search(value) or "\n" in value:
            raise ValueError("must be plain text on one line")
        return value.strip()

    @field_validator("flavour_profile")
    @classmethod
    def profile_unknown_links_plain(cls, value):
        return demote_unknown_links(value)

    @field_validator("summary", "description", "maturation", "who_it_may_suit")
    @classmethod
    def no_tag_links(cls, value):
        if value is not None and TAG_LINK.search(value):
            raise ValueError("flavour links belong only in tasting sections")
        return value

    @model_validator(mode="after")
    def region_only_for_scotland(self):
        if self.country == "Scotland" and self.region is None:
            raise ValueError("Scottish whisky needs a region")
        if self.country != "Scotland" and self.region is not None:
            raise ValueError("region is only for Scottish whisky")
        # Tag pages come from the Flavour_* fields, so the profile may only
        # link terms already declared by a tasting stage.
        declared = set(self.nose.terms + self.taste.terms + self.finish.terms)
        unknown = {t for _, t in TAG_LINK.findall(self.flavour_profile)} - declared
        if unknown:
            raise ValueError(f"flavour profile links terms not in nose/taste/finish: {sorted(unknown)}")
        return self


# ---- Research document ----------------------------------------------------

def parse_research(text):
    """Split a 02-Research document into (header dict, body text).

    Buy_options become a list of dicts; Listed_as a list of strings.
    """
    head, _, body = text.partition("\n\n")
    header, current = {}, None
    for line in head.splitlines():
        if not line.startswith(" "):
            key, _, value = line.partition(":")
            current = key.strip()
            header[current] = value.strip() or []
        elif line.strip().startswith("- ") and isinstance(header[current], list):
            item = line.strip()[2:]
            if current == "Buy_options":
                key, _, value = item.partition(":")
                header[current].append({key.strip(): value.strip()})
            else:
                header[current].append(item)
        elif current == "Buy_options" and header[current]:
            key, _, value = line.strip().partition(":")
            header[current][-1][key.strip()] = value.strip()
    return header, body.strip()


PACK_WORDS = re.compile(r"glass|gift|tin|pack|bundle|set\b|miniature", re.IGNORECASE)


def buy_links(options):
    """One affiliate link per retailer as (retailer, url), in first-listing order.

    Feed links are already Adtraction wrappers for the exact listing, so they are
    kept verbatim. A retailer can list the same bottle twice (e.g. a gift-pack
    variant); the plain-looking listing wins so the page has one button each.
    """
    chosen = {}
    for option in options:
        retailer, url = option.get("Buy_retailer", "").strip(), option.get("Buy_url", "").strip()
        if not retailer or not url.startswith("https://") or re.search(r"\s", url):
            continue
        if LINK_SEPARATOR.strip() in url or RETAILER_URL_SEPARATOR.strip() in retailer + url:
            raise ValueError(f"buy link cannot be stored safely: {retailer}")
        destination = url.rpartition("url=")[2]
        rank = bool(PACK_WORDS.search(destination))
        if retailer not in chosen or rank < chosen[retailer][0]:
            chosen[retailer] = (rank, url)
    return [(retailer, url) for retailer, (_, url) in chosen.items()]


def pick_image(options, choose=random.choice):
    """One Image_url for the article, picked at random from the listings that have one.

    Retailers' pictures of the same bottle are interchangeable; a random pick
    spreads the traffic, and the site renders a single image.
    """
    images = sorted({o["Image_url"].strip() for o in options if o.get("Image_url", "").strip()})
    if not images:
        return ""
    return choose(images)


# ---- Rendering ------------------------------------------------------------

def style_label(article):
    word = "whiskey" if article.country in ("Ireland", "United States") else "whisky"
    if article.style in ("Bourbon", "Rye", "Wheat"):
        return f"{article.style} whiskey" if article.style != "Bourbon" else "Bourbon whiskey"
    return f"{article.style} {word}"


def page_title(article):
    """The page Title, which Pelican turns into both heading and URL slug.

    The product name plus its style ("Benriach The Smoky Twelve Single Malt
    Whisky") keeps URLs aligned with the site's established title-derived slugs.
    """
    name = article.name.strip()
    if re.search(r"whisk", name, re.IGNORECASE):
        return name
    label = style_label(article).title().split()
    have = name.casefold().split()
    # Skip words the name already ends with ("... Straight Bourbon" + "Bourbon Whiskey").
    for overlap in range(min(len(label), len(have)), 0, -1):
        if have[-overlap:] == [word.casefold() for word in label[:overlap]]:
            label = label[overlap:]
            break
    return " ".join([name, *label])


def buyer_tags(article):
    tags = {"Scotland": "Scotch", "Ireland": "Irish", "Japan": "Japanese"}
    out = [tags[article.country]] if article.country in tags else []
    if article.style == "Single malt":
        out.append("Single malt")
    if article.region:
        out.append(article.region)
    out.append(article.distillery)
    return out


def render(article, header):
    options = header.get("Buy_options") or []
    links = buy_links(options)
    style = style_label(article)
    tags = buyer_tags(article)
    problems = list(buyer_problems(article.country, style, tags, generated=True))
    if problems:
        raise ValueError("; ".join(problems))

    abv = f"{article.abv:g}" if article.abv is not None else ""
    meta = [
        ("Title", page_title(article)),
        ("Summary", article.summary),
        ("Tags", ", ".join(f"[[{t}]]" for t in tags)),
        ("Discovery_tags", "; ".join(dict.fromkeys(article.discovery_tags))),
        ("Region", article.region or ""),
        ("Country", article.country),
        ("Style", style),
        ("Age", f"{article.age} years" if article.age else ""),
        ("ABV", abv),
        ("Bottle_size", header.get("Size", "")),
        ("Flavour_nose", "; ".join(article.nose.terms)),
        ("Flavour_taste", "; ".join(article.taste.terms)),
        ("Flavour_finish", "; ".join(article.finish.terms)),
        ("Image_url", pick_image(options)),
        ("Buy_links", format_buy_links(links)),
    ]
    glance = [
        ("Distillery", f"[[{article.distillery}]]"),
        ("Region", f"[[{article.region}]], Scotland" if article.region else ""),
        ("Country", "" if article.region else article.country),
        ("Style", style),
        ("Age", f"{article.age} years" if article.age else ""),
        ("ABV", f"{abv}%" if abv else ""),
        ("Maturation", article.maturation or ""),
    ]
    lines = [f"{key}: {value}" for key, value in meta if value]
    lines += ["", article.description.strip(), "", "<!-- PELICAN_END_SUMMARY -->", "", "## At a glance", ""]
    lines += [f"- **{key}:** {value}" for key, value in glance if value]
    for heading, text in (
        ("Nose", article.nose.prose),
        ("Taste", article.taste.prose),
        ("Finish", article.finish.prose),
        ("Flavour profile", article.flavour_profile),
        ("Who it may suit", article.who_it_may_suit),
    ):
        lines += ["", f"## {heading}", "", text.strip()]
    return "\n".join(lines) + "\n"


# ---- Model ----------------------------------------------------------------

SYSTEM_PROMPT = dedent("""\
    You write tasting-note articles for an independent whisky site.

    You will be given a research document: metadata about one whisky product
    (retailer listing titles, size) followed by text scraped from several
    websites. Some pages are noise or failed to load; ignore them.

    Rules:
    - Use only facts the research supports. Prefer the producer for age, ABV,
      casks and region. Never invent casks, ages or awards; use null instead.
    - Write original, warm but plain prose; do not copy sentences verbatim
      and avoid marketing superlatives.
    - Country is where it was distilled. Region only for Scotland.
    - In nose, taste, finish and flavour profile, link flavours on first mention
      as [word]({{tag}}term). "term" MUST be one of these canonical terms:
      {vocabulary}
      Other flavours stay as plain unlinked words.
    - Name the spice when you can (cinnamon, nutmeg, clove, black pepper, rye
      spice); use plain "spice" only when the research does not say which.
    - flavour_profile may only link terms already linked in nose, taste or finish.
    - Region is required for Scotland and must be null for every other country.
    - Use "peat smoke" only for peated whisky; "wood smoke" otherwise.

    Example tasting prose:
    nose: "[cinnamon]({{tag}}cinnamon) and raisin-like [dried fruit]({{tag}}dried fruit) sit alongside stewed red fruit, with [honey]({{tag}}honey) and a floral touch of [malt]({{tag}}malt)."
    taste: "Red [apple]({{tag}}apple) and plum-like [stone fruit]({{tag}}stone fruit) meet marmalade-like [orange]({{tag}}orange), [vanilla]({{tag}}vanilla) and [dark chocolate]({{tag}}dark chocolate)."
    finish: "[ginger]({{tag}}ginger) and [cinnamon]({{tag}}cinnamon) carry through into a sweet, fruit-studded flapjack note, with [dried fruit]({{tag}}dried fruit)."
    """).format(vocabulary="; ".join(VOCABULARY))


def model():
    return ChatOpenAI(
        base_url=f"http://{local_host()}:4000/v1",
        api_key=os.environ['LITELLM_MASTER_KEY'],
        model="gemma-4-31b-it",
        # temperature=0.3,
        # The local model is slow by design; the run is meant to go overnight.
        timeout=6 * 3600,
        max_tokens=16000,
    )


class Researcher(Builder[str, str]):
    async def build(self, input: str) -> str:
        header, body = parse_research(input)
        head = input.partition("\n\n")[0]
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"{head}\n\n{body[:MAX_RESEARCH_CHARS]}"),
        ]
        # The local MLX server 500s on response_format json_schema/json_object,
        # so use tool calling; pydantic still validates the arguments and any
        # error propagates: no article is better than a bad one.
        structured = model().with_structured_output(
            Article, method="function_calling", include_raw=True)
        for attempt in range(1, ATTEMPTS + 1):
            unknown_terms.clear()  # Validation runs inside ainvoke, so reset first.
            result = await structured.ainvoke(messages)
            try:
                if result["parsing_error"] is not None:
                    raise result["parsing_error"]
                article = result["parsed"] or article_from_content(result["raw"].content)
                text = render(article, header)
                if record_candidates(unknown_terms, article.name):
                    print(f"unlinked flavours not in the vocabulary: {sorted(set(unknown_terms))}",
                          file=sys.stderr)
                return text
            except (ValueError, RuntimeError) as error:  # ValidationError is a ValueError
                problems = describe_problems(error)
                if attempt == ATTEMPTS:
                    # The langchain/pydantic traceback adds nothing to the problem list.
                    raise RuntimeError(f"rejected after {ATTEMPTS} attempts:\n{problems}") from None
                print(f"attempt {attempt} rejected:\n{problems}", file=sys.stderr)
                messages = messages[:2] + feedback(result.get("raw"), problems)


def describe_problems(error):
    """Plain list of what to fix: one line per field, no pydantic boilerplate."""
    if not isinstance(error, ValidationError):
        return str(error)
    lines = []
    for item in error.errors(include_url=False):
        where = ".".join(str(part) for part in item["loc"]) or "the answer"
        message = item["msg"].removeprefix("Value error, ")
        seen = str(item.get("input", ""))
        # For a missing field the "input" is the whole answer, which only adds noise.
        shown = (f" (you wrote: {seen[:200]!r})"
                 if seen and item["loc"] and item["type"] != "missing" else "")
        lines.append(f"- {where}: {message}{shown}")
    return "\n".join(lines)


def feedback(raw, problems):
    """Messages that show the model its rejected answer and why.

    A tool call is answered with a ToolMessage carrying the error, which is the
    form tool-calling models expect; a reply written as plain text is echoed
    back before the correction.
    """
    instruction = ("Call the tool again with the whole corrected article, from the "
                   "same research, fixing every problem.")
    calls = getattr(raw, "tool_calls", None) or []
    if calls:
        return [raw, *[ToolMessage(content=f"Rejected. Fix these problems:\n{problems}",
                                   tool_call_id=call["id"]) for call in calls],
                HumanMessage(content=instruction)]
    previous = str(getattr(raw, "content", "") or "")[:6000]
    parts = [AIMessage(content=previous)] if previous else []
    return parts + [HumanMessage(content=f"That was rejected. Fix these problems:\n{problems}\n{instruction}")]


JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)


GEMMA_QUOTE = '<|"|>'
BARE_KEY = re.compile(r'([{,]\s*)([A-Za-z_]\w*)(\s*:)')
JSON_STRING = re.compile(r'"(?:[^"\\]|\\.)*"')


def quote_bare_keys(text):
    """Quote unquoted keys ({abv: 46} -> {"abv": 46}) outside string values."""
    out, last = [], 0
    for match in JSON_STRING.finditer(text):
        out += [BARE_KEY.sub(r'\1"\2"\3', text[last:match.start()]), match.group(0)]
        last = match.end()
    return "".join(out + [BARE_KEY.sub(r'\1"\2"\3', text[last:])])


def repair_native_json(text):
    """Turn the model's native tool-call syntax into JSON.

    The local model sometimes writes ``{abv:57.1,name:<|"|>Glen Ord<|"|>}``:
    keys unquoted and strings delimited by ``<|"|>`` (so they may hold raw
    quotes). Text between delimiters is a string; the rest is structure.
    """
    if GEMMA_QUOTE not in text:
        return quote_bare_keys(text)
    parts = text.split(GEMMA_QUOTE)
    return "".join(
        json.dumps(part) if index % 2 else BARE_KEY.sub(r'\1"\2"\3', part)
        for index, part in enumerate(parts)
    )


def article_from_content(content):
    """Validate JSON the model wrote as text instead of a tool call.

    The local model sometimes ignores tool_choice; the schema is still enforced.
    """
    match = JSON_BLOCK.search(str(content))
    if not match:
        raise RuntimeError(f"model returned no Article JSON: {str(content)[:2000]}")
    text = match.group(0)
    try:
        return Article.model_validate_json(text)
    except ValueError:
        repaired = repair_native_json(text)
        if repaired == text:
            raise
        return Article.model_validate_json(repaired)


if __name__ == "__main__":
    print(asyncio.run(Researcher().build(sys.stdin.read())), end="")
