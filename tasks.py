import re
from pathlib import Path

from invoke import task
from invoke.exceptions import Exit

import voltaire

namespace = voltaire.site()

CONTENT_DIR = Path(__file__).parent / "Whisky"

# Everything the home page cards and flavours.json depend on, plus editorial musts.
REQUIRED_METADATA = (
    "Title",
    "Summary",
    "Tags",
    "Discovery_tags",
    "Flavour_nose",
    "Flavour_taste",
    "Flavour_finish",
)
# Optional when editorial rights or approved affiliate tracking are unavailable.
URL_METADATA = ("Image_url", "Buy_url")
REQUIRED_SECTIONS = ("Nose", "Taste", "Finish")

METADATA_LINE = re.compile(r"^([A-Za-z][\w-]*):\s*(.*)$")
HEADING = re.compile(r"^##\s+(.+?)\s*#*\s*$", re.MULTILINE)


def _split_review(text):
    """Split a Pelican Markdown file into (metadata, body).

    Metadata is the leading block of ``Key: value`` lines, ended by a blank line.
    """
    lines = text.lstrip("\ufeff").splitlines()
    metadata = {}
    for i, line in enumerate(lines):
        if not line.strip():
            return metadata, "\n".join(lines[i + 1:])
        match = METADATA_LINE.match(line)
        if not match:
            return metadata, "\n".join(lines[i:])
        metadata[match.group(1).lower()] = match.group(2).strip()
    return metadata, ""


def _review_problems(path):
    metadata, body = _split_review(path.read_text(encoding="utf-8"))
    problems = []

    for field in REQUIRED_METADATA:
        if not metadata.get(field.lower()):
            problems.append(f"missing or empty frontmatter: {field}")

    for field in URL_METADATA:
        value = metadata.get(field.lower())
        if value and not value.startswith(("https://", "http://")):
            problems.append(f"{field} is not an http(s) URL")

    headings = {heading.casefold() for heading in HEADING.findall(body)}
    for section in REQUIRED_SECTIONS:
        if section.casefold() not in headings:
            problems.append(f"missing section: ## {section}")

    has_buy_url = bool(metadata.get("buy_url"))
    has_where_to_buy = "where to buy" in headings
    if has_buy_url and not has_where_to_buy:
        problems.append("Buy_url requires section: ## Where to buy")
    if has_where_to_buy and not has_buy_url:
        problems.append("section ## Where to buy requires Buy_url")

    return problems


@task(help={"path": "Folder of reviews to check (default: Whisky/)"})
def check(c, path=None):
    """Fail unless every review has the required frontmatter and sections."""
    folder = Path(path) if path else CONTENT_DIR
    # Files starting with "_" (e.g. _home.md) are site pages, not reviews.
    reviews = sorted(p for p in folder.glob("*.md") if not p.name.startswith("_"))

    failures = {p: problems for p in reviews if (problems := _review_problems(p))}
    for review, problems in failures.items():
        print(f"✗ {review.name}")
        for problem in problems:
            print(f"    - {problem}")

    if failures:
        raise Exit(f"\n{len(failures)} of {len(reviews)} reviews failed checks.", code=1)
    print(f"✓ All {len(reviews)} reviews passed.")


namespace.add_task(check)
