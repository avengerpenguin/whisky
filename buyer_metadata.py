"""Shared buyer classification rules for published and generated reviews."""

import re

ORIGINS = {"scotland": "scotch", "japan": "japanese", "ireland": "irish"}
ORIGIN_TAGS = {
    "scotland": {"scotland", "scotch", "scotch whisky", "blended scotch", "blended scotch whisky"},
    "japan": {"japan", "japanese", "japanese whisky", "japanese whiskey"},
    "ireland": {"ireland", "irish", "irish whisky", "irish whiskey"},
}
SINGLE_MALT_TAGS = {"single malt", "single malt whisky", "single malt whiskey"}
CANONICAL_SINGLE_MALT = {"single malt whisky", "single malt whiskey"}
# Exact forms used by older reviews. Do not match a component of a blend.
SINGLE_MALT_STYLES = CANONICAL_SINGLE_MALT | {
    "single malt scotch whisky", "highland single malt scotch whisky",
    "organic single malt scotch whisky", "unpeated single malt scotch whisky",
    "peated and unpeated single malt scotch whisky",
}


def normalise(value):
    return " ".join(str(value or "").casefold().split())


def buyer_tags(values):
    names = set()
    for value in values:
        name = normalise(getattr(value, "name", value))
        if name.startswith("[[") and name.endswith("]]"):
            name = normalise(name[2:-2])
        names.add(name)
    return names


def _origins(tags):
    return {origin for origin, aliases in ORIGIN_TAGS.items() if tags & aliases}


def buyer_categories(country, style, tags):
    """Classify by explicit fields, or unambiguous exact tags for legacy gaps."""
    country, style = normalise(country), normalise(style)
    names = buyer_tags(tags)
    if not country:
        candidates = _origins(names)
        if len(candidates) == 1:
            country = next(iter(candidates))
    categories = [ORIGINS[country]] if country in ORIGINS else []
    if style in SINGLE_MALT_STYLES or (not style and names & SINGLE_MALT_TAGS):
        categories.append("single-malt")
    return categories


def buyer_problems(country, style, tags, *, generated=False):
    """Report inconsistent evidence; generated reviews also require canonical fields."""
    country, style = normalise(country), normalise(style)
    names = buyer_tags(tags)
    origins = _origins(names)
    if generated:
        for field, value in (("Country", country), ("Style", style)):
            if not value:
                yield f"missing or empty {field} metadata"
    for field, value in (("Country", country), ("Style", style)):
        if value == "unknown":
            yield f"{field}: Unknown must be resolved before publication"
    if country:
        for origin in sorted(origins - {country}):
            yield f"{ORIGINS[origin].title()} buyer tag conflicts with Country: {country}"
        if generated and country in ORIGINS and ORIGINS[country] not in names:
            yield f"Country: {country} requires the {ORIGINS[country].title()} buyer tag"
    elif len(origins) > 1:
        yield "conflicting buyer origin tags: " + ", ".join(sorted(origins))
    if generated and style not in CANONICAL_SINGLE_MALT and re.search(r"\bsingle[\s-]+malts?\b", style):
        yield "use a canonical single malt Style only for a verified single malt, not a blend"
    if style and style not in SINGLE_MALT_STYLES and names & SINGLE_MALT_TAGS:
        yield f"Single malt buyer tag conflicts with Style: {style}"
    if generated and style in CANONICAL_SINGLE_MALT and "single malt" not in names:
        yield f"Style: {style} requires the Single malt buyer tag"
