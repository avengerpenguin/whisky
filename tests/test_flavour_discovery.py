import unittest
from types import SimpleNamespace

from flavour_discovery import _build_catalogue


class DiscoveryStylesTest(unittest.TestCase):
    def test_only_supported_styles_are_published_in_browsing_order(self):
        review = SimpleNamespace(
            title="Review", url="review/",
            discovery_tags="Bold; Coastal; Fruity; Rich; Sherried; Smoky; Spicy; Sweet; sweet",
        )
        catalogue, collections = _build_catalogue([review])
        expected = ["sweet", "fruity", "smoky", "sherried", "coastal"]

        self.assertEqual([tag["slug"] for tag in catalogue["tags"]], expected)
        self.assertEqual(catalogue["reviews"][0]["discovery_tags"], expected)
        self.assertEqual(set(collections), set(expected))
        self.assertTrue(all(tag["count"] == 1 for tag in catalogue["tags"]))

    def test_retired_style_does_not_hide_a_review_or_its_notes(self):
        review = SimpleNamespace(
            title="Rye", url="rye/", discovery_tags="spicy", flavour_taste="rye spice",
        )
        catalogue, collections = _build_catalogue([review])

        self.assertEqual(catalogue["tags"], [])
        self.assertEqual(collections, {})
        self.assertEqual(catalogue["reviews"][0]["discovery_tags"], [])
        self.assertEqual(catalogue["reviews"][0]["flavour_taste"], "rye spice")
