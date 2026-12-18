"""Write a whisky article from one 02-Research document.

The model only reads the research and fills a strict schema; buy links,
images and the article layout come from code. Any schema or editorial
problem raises, so make never keeps a bad article.

    python3 -m generation.research < 02-Research/<distillery>/<bottle>.md
"""

import asyncio
import random
import re
import sys
from pathlib import Path
from textwrap import dedent
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field, field_validator, model_validator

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


def flavour_vocabulary(path=VOCABULARY_FILE):
    """Canonical terms from the first column of the vocabulary table."""
    terms = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) > 1 and cells[1].startswith("`"):
            terms.append(cells[0])
    return terms


VOCABULARY = flavour_vocabulary()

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

    @field_validator("prose")
    @classmethod
    def links_use_vocabulary(cls, prose):
        targets = [target for _, target in TAG_LINK.findall(prose)]
        if not targets:
            raise ValueError("needs at least one [word]({tag}term) flavour link")
        unknown = sorted(set(targets) - set(VOCABULARY))
        if unknown:
            raise ValueError(f"flavour links outside the vocabulary: {unknown}")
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

    @field_validator("name", "distillery")
    @classmethod
    def plain_text(cls, value):
        if WIKILINK_CHARS.search(value) or "\n" in value:
            raise ValueError("must be plain text on one line")
        return value.strip()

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


LINK_SEPARATOR = "; "
RETAILER_URL_SEPARATOR = " | "


def buy_links(options):
    """Every listing's affiliate link as (retailer, url), first listing order, no repeats.

    Feed links are already Adtraction wrappers for the exact listing, so they are
    kept verbatim; the site may only show them once it accepts affiliate links.
    """
    links = []
    for option in options:
        retailer, url = option.get("Buy_retailer", "").strip(), option.get("Buy_url", "").strip()
        if not retailer or not url.startswith("https://") or re.search(r"\s", url):
            continue
        if LINK_SEPARATOR.strip() in url or RETAILER_URL_SEPARATOR.strip() in retailer + url:
            raise ValueError(f"buy link cannot be stored safely: {retailer}")
        if (retailer, url) not in links:
            links.append((retailer, url))
    return links


def pick_image(options, choose=random.choice):
    """One Image_url for the article, picked at random from the listings that have one.

    Retailers' pictures of the same bottle are interchangeable; a random pick
    spreads the traffic, and the site renders a single image.
    """
    images = sorted({o["Image_url"].strip() for o in options if o.get("Image_url", "").strip()})
    if not images:
        return ""
    return choose(images)


def format_buy_links(links):
    """Single Buy_links metadata value: 'Retailer | URL; Retailer | URL'."""
    return LINK_SEPARATOR.join(f"{retailer}{RETAILER_URL_SEPARATOR}{url}" for retailer, url in links)


def parse_buy_links(value):
    """Inverse of format_buy_links; the empty string gives no links."""
    if not value.strip():
        return []
    return [tuple(part.split(RETAILER_URL_SEPARATOR, 1)) for part in value.split(LINK_SEPARATOR)]


# ---- Rendering ------------------------------------------------------------

def style_label(article):
    word = "whiskey" if article.country in ("Ireland", "United States") else "whisky"
    if article.style in ("Bourbon", "Rye", "Wheat"):
        return f"{article.style} whiskey" if article.style != "Bourbon" else "Bourbon whiskey"
    return f"{article.style} {word}"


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
        ("Title", article.name),
        ("Summary", article.summary),
        ("Tags", ", ".join(f"[[{t}]]" for t in tags)),
        ("Discovery_tags", "; ".join(dict.fromkeys(article.discovery_tags))),
        ("Region", article.region or ""),
        ("Country", article.country),
        ("Style", style),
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
        base_url=f"http://{local_host()}:5276/v1",
        api_key="dummy",
        model="McG-221/Gemory-26B-A4B-SOMPOA-mlx-8Bit",
        temperature=0.3,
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
            result = await structured.ainvoke(messages)
            try:
                if result["parsing_error"] is not None:
                    raise result["parsing_error"]
                article = result["parsed"] or article_from_content(result["raw"].content)
                return render(article, header)
            except (ValueError, RuntimeError) as error:  # ValidationError is a ValueError
                if attempt == ATTEMPTS:
                    raise
                print(f"attempt {attempt} rejected: {error}", file=sys.stderr)
                messages = messages[:2] + [HumanMessage(content=(
                    f"Your previous answer was rejected:\n{error}\n"
                    "Answer again from the same research, fixing every problem."
                ))]


JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)


def article_from_content(content):
    """Validate JSON the model wrote as text instead of a tool call.

    The local model sometimes ignores tool_choice; the schema is still enforced.
    """
    match = JSON_BLOCK.search(str(content))
    if not match:
        raise RuntimeError(f"model returned no Article JSON: {str(content)[:2000]}")
    return Article.model_validate_json(match.group(0))


if __name__ == "__main__":
    print(asyncio.run(Researcher().build(sys.stdin.read())), end="")
