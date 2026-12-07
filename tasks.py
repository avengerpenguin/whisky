import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from invoke import task
from invoke.exceptions import Exit

import voltaire

namespace = voltaire.site()

CONTENT_DIR = Path(__file__).parent / "Whisky"
OUTPUT_DIR = Path(__file__).parent / "output"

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

    # The page template renders the purchase button and affiliate disclosure from
    # Buy_url/Buy_retailer, so review bodies must not duplicate it.
    if "where to buy" in headings:
        problems.append("do not author ## Where to buy; it is rendered from Buy_url")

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


class _LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src") and value:
                self.links.append(value)


def _target_exists(url, output):
    """True if a root-relative URL resolves to a file in the output folder."""
    path = unquote(urlsplit(url).path)
    target = output / path.lstrip("/")
    if path.endswith("/"):
        target = target / "index.html"
    return target.is_file()


@task(help={"output": "Built site folder to check (default: output/)"})
def links(c, output=None):
    """Fail if any internal link in the built site points at a missing file."""
    root = Path(output) if output else OUTPUT_DIR
    if not root.is_dir():
        raise Exit(f"{root} does not exist; build the site first.", code=1)

    broken = {}
    for page in sorted(root.rglob("*.html")):
        collector = _LinkCollector()
        collector.feed(page.read_text(encoding="utf-8"))
        for url in collector.links:
            # Only root-relative links; skip external, mailto:, data: and #fragments.
            if url.startswith("/") and not url.startswith("//") and not _target_exists(url, root):
                broken.setdefault(url, set()).add(str(page.relative_to(root)))

    # The home page builds card and tag links from flavours.json at runtime.
    catalogue = root / "flavours.json"
    if catalogue.is_file():
        data = json.loads(catalogue.read_text(encoding="utf-8"))
        urls = [t["url"] for t in data.get("tags", [])]
        urls += [r["url"] for r in data.get("reviews", [])]
        urls += [s["url"] for r in data.get("reviews", []) for s in r.get("similar", [])]
        for url in urls:
            if not _target_exists(f"/{url}", root):
                broken.setdefault(f"/{url}", set()).add("flavours.json")

    for url, pages in sorted(broken.items()):
        shown = ", ".join(sorted(pages)[:3]) + (f" (+{len(pages) - 3} more)" if len(pages) > 3 else "")
        print(f"✗ {url}  ← {shown}")
    if broken:
        raise Exit(f"\n{len(broken)} broken internal links.", code=1)
    print("✓ No broken internal links.")


namespace.add_task(check)
namespace.add_task(links)
