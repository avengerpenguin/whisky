from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from invoke.exceptions import Exit

from tasks import check, _review_problems


BASE = (
    "Title: Bottle\nSummary: Example\nTags: [[Bottle]]\nDiscovery_tags: fruity\n"
    "Country: Scotland\nStyle: Single malt Scotch whisky\n"
)
OVERVIEW = "Tasting_format: overview\n\n## Flavour profile\n\nPear and mint.\n"
TRACKER = "https://go.adt253.net/t/t"
DESTINATION = "https://www.masterofmalt.com/whiskies/barton-1792/1792-small-batch-whiskey/"


class ReviewCheckTest(unittest.TestCase):
    def test_checks_nested_reviews_and_skips_underscore_pages(self):
        with TemporaryDirectory() as directory:
            nested = Path(directory) / "Distillery" / "Series"
            nested.mkdir(parents=True)
            (nested / "_index.md").write_text("Not a review", encoding="utf-8")
            review = nested / "Bottle.md"
            review.write_text("Title: Bottle\n", encoding="utf-8")
            output = StringIO()
            with redirect_stdout(output), self.assertRaisesRegex(Exit, "1 of 1 reviews failed"):
                check.body(None, directory)
            self.assertIn(str(review.relative_to(directory)), output.getvalue())

    def test_fails_when_no_reviews_are_found(self):
        with TemporaryDirectory() as directory:
            with self.assertRaisesRegex(Exit, "No reviews found"):
                check.body(None, directory)

    def test_country_and_style_are_required_even_with_buyer_tags(self):
        base = BASE.replace("Tags: [[Bottle]]", "Tags: [[Scotch]], [[Single malt]]")
        with TemporaryDirectory() as directory:
            review = Path(directory) / "Bottle.md"
            review.write_text(base + OVERVIEW, encoding="utf-8")
            self.assertEqual(_review_problems(review), [])
            for line in ("Country: Scotland", "Style: Single malt Scotch whisky"):
                field = line.split(":")[0]
                for replacement in ("", f"{field}:  \n"):
                    with self.subTest(field=field, replacement=replacement):
                        review.write_text(base.replace(line + "\n", replacement) + OVERVIEW, encoding="utf-8")
                        self.assertEqual(_review_problems(review), [f"missing or empty frontmatter: {field}"])

    def test_unknown_buyer_fields_fail_but_verified_multinational_origin_passes(self):
        with TemporaryDirectory() as directory:
            review = Path(directory) / "Bottle.md"
            base = BASE.replace("Country: Scotland", "Country: Multinational").replace(
                "Style: Single malt Scotch whisky", "Style: Blended malt whisky"
            )
            review.write_text(base + OVERVIEW, encoding="utf-8")
            self.assertEqual(_review_problems(review), [])
            review.write_text(base.replace("Multinational", "  uNkNoWn  ").replace(
                "Blended malt whisky", "UNKNOWN"
            ) + OVERVIEW, encoding="utf-8")
            self.assertEqual(_review_problems(review), [
                "Country: Unknown must be resolved before publication",
                "Style: Unknown must be resolved before publication",
            ])

    def test_buy_url_allows_absent_and_direct_product_links(self):
        with TemporaryDirectory() as directory:
            review = Path(directory) / "Bottle.md"
            for frontmatter in (
                "",
                "Buy_url: \n",
                f"Buy_url: {DESTINATION}\n",
                f"Buy_url: {DESTINATION}?countryCodeShort=GB&currencyCode=GBP&sku=32356\n",
            ):
                with self.subTest(frontmatter=frontmatter):
                    review.write_text(BASE + frontmatter + OVERVIEW, encoding="utf-8")
                    self.assertEqual(_review_problems(review), [])

    def test_buy_url_rejects_tracking_and_noncanonical_hosts(self):
        with TemporaryDirectory() as directory:
            review = Path(directory) / "Bottle.md"
            for url, message in (
                (f"{TRACKER}?as=2141145750&url={DESTINATION}", "must use https://"),
                ("https://adtr.co/example", "must use https://"),
                (DESTINATION.replace("https://", "http://"), "must use https://"),
                ("https://masterofmalt.com/whiskies/bottle/", "must use https://"),
                ("https://www.masterofmalt.com", "must use https://"),
                ("https://www.masterofmalt.com.evil.test/bottle/", "must use https://"),
                ("https://www.masterofmalt.com@evil.test/bottle/", "must use https://"),
                ("https://user@www.masterofmalt.com/bottle/", "must use https://"),
                ("https://www.masterofmalt.com:443/bottle/", "must use https://"),
                ("https://www.masterofmalt.com\\@evil.test/bottle/", "must use https://"),
                ("https://www.masterofmalt.com/whis\tkies/", "is malformed"),
                (f"{DESTINATION}?sku=32356&amp;currencyCode=GBP", "HTML-escaped"),
            ):
                with self.subTest(url=url):
                    review.write_text(BASE + f"Buy_url: {url}\n" + OVERVIEW, encoding="utf-8")
                    problems = _review_problems(review)
                    self.assertEqual(len(problems), 1)
                    self.assertTrue(problems[0].startswith("Buy_url "))
                    self.assertIn(message, problems[0])

    def test_overview_requires_profile_without_stage_fields_or_sections(self):
        with TemporaryDirectory() as directory:
            review = Path(directory) / "Bottle.md"
            overview = BASE + "Tasting_format: overview\n"
            profile = "\n## Flavour profile\n\nPear and mint.\n"
            review.write_text(overview + profile, encoding="utf-8")
            self.assertEqual(_review_problems(review), [])
            review.write_text(overview + "Flavour_nose: pear\n\n## Nose\n", encoding="utf-8")
            self.assertEqual(_review_problems(review), [
                "overview requires section: ## Flavour profile",
                "overview must not include stage-specific flavour metadata",
                "overview must not include stage-specific tasting sections",
            ])
            review.write_text(BASE + profile, encoding="utf-8")
            self.assertIn("missing or empty frontmatter: Flavour_nose", _review_problems(review))
