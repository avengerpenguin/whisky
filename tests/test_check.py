from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from invoke.exceptions import Exit

from tasks import check, _review_problems


BASE = "Title: Bottle\nSummary: Example\nTags: [[Bottle]]\nDiscovery_tags: fruity\n"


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
