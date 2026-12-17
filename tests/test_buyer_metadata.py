from types import SimpleNamespace
import unittest

from buyer_metadata import buyer_categories, buyer_problems
from buyer_taxonomy import _add_buyer_taxonomy_context


class BuyerMetadataTest(unittest.TestCase):
    def test_exact_legacy_tags_can_supply_independent_categories(self):
        tags = [SimpleNamespace(name="[[ Japanese   whisky ]]"), "[[Japan]]", "[[Single malt]]"]
        self.assertEqual(buyer_categories(None, None, tags), ["japanese", "single-malt"])
        self.assertEqual(buyer_categories(None, None, ["Blended Scotch"]), ["scotch"])
        self.assertEqual(buyer_categories(None, None, ["The Scotch Malt Whisky Society"]), [])

    def test_conflicting_origin_tags_do_not_override_explicit_origin(self):
        tags = ["[[Irish]]", "[[Japanese]]", "[[Single malt]]"]
        self.assertEqual(buyer_categories(None, None, tags), ["single-malt"])
        self.assertEqual(buyer_categories("Japan", None, tags), ["japanese", "single-malt"])
        self.assertEqual(buyer_categories("Spain", None, tags), ["single-malt"])
        self.assertEqual(buyer_categories("Unknown", "Unknown", tags), [])
        self.assertIn("conflicting buyer origin tags", next(buyer_problems(None, None, tags)))

    def test_blends_do_not_inherit_single_malt_from_components_or_tags(self):
        tags = ["Single malt"]
        self.assertEqual(buyer_categories("Scotland", "Blend of single malts", tags), ["scotch"])
        self.assertIn("conflicts with Style", next(buyer_problems(None, "Blended malt whisky", tags)))
        self.assertEqual(buyer_categories("Ireland", "Single malt whiskey", ()), ["irish", "single-malt"])

    def test_collection_and_filter_map_use_same_membership(self):
        pages = [SimpleNamespace(title="Bottle", url="bottle/", tags=["Irish", "Single malt"])]
        generator = SimpleNamespace(context={"pages": pages})
        _add_buyer_taxonomy_context(generator)
        context = generator.context
        self.assertEqual(context["buyer_categories_by_url"], {"bottle/": ["irish", "single-malt"]})
        self.assertEqual({cat["slug"]: cat["count"] for cat in context["buyer_taxonomy"]},
                         {"scotch": 0, "japanese": 0, "irish": 1, "single-malt": 1})
