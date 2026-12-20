"""Buy links, URL redirects and publishing generated articles into Whisky/."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from buy_links import buy_link_records, buy_links_problems, format_buy_links, parse_buy_links
from flavour_discovery import _review_record
from generation.publish import legacy_key, publish
from generation.redirects import add_pairs, read_pairs, seed_pairs, title_slug
from redirects import resolve

HTFW = "https://go.adt242.com/t/t?a=1&url=https://www.htfw.com/bottle"
LFW = "https://to.lochfynewhiskies.com/t/t?a=2&url=https://www.lochfynewhiskies.com/bottle"


class BuyLinksTest(unittest.TestCase):
    def test_round_trip(self):
        links = [("Hard to Find Whisky", HTFW), ("Loch Fyne Whiskies", LFW)]
        self.assertEqual(parse_buy_links(format_buy_links(links)), links)

    def test_non_http_entries_are_dropped(self):
        self.assertEqual(parse_buy_links("Shop | javascript:alert(1); Shop2"), [])

    def test_logo_slug_only_when_the_file_exists(self):
        with TemporaryDirectory() as logos:
            value = format_buy_links([("Loch Fyne Whiskies", LFW), ("Hard to Find Whisky", HTFW)])
            (Path(logos) / "loch-fyne-whiskies.svg").write_text("<svg/>")
            records = buy_link_records(value, logos)
        self.assertEqual([r["slug"] for r in records], ["loch-fyne-whiskies", ""])

    def test_check_requires_https_adtraction_links(self):
        self.assertEqual(list(buy_links_problems(format_buy_links([("A", HTFW)]))), [])
        self.assertEqual(len(list(buy_links_problems("A | https://example.com/x"))), 1)
        self.assertEqual(len(list(buy_links_problems("A | https://go.adt242.com/x; junk"))), 1)

    def test_catalogue_record_has_all_links_and_age(self):
        page = SimpleNamespace(title="Bottle", url="bottle/", age="12 years",
                               buy_links=format_buy_links([("A", HTFW), ("B", LFW)]))
        record = _review_record(page)
        self.assertEqual([link["retailer"] for link in record["buy_links"]], ["A", "B"])
        self.assertEqual(record["age_years"], "12")

    def test_catalogue_falls_back_to_legacy_buy_url(self):
        page = SimpleNamespace(title="Bottle", url="bottle/", buy_url="https://www.masterofmalt.com/x/")
        self.assertEqual(_review_record(page)["buy_links"],
                         [{"retailer": "Master of Malt", "url": "https://www.masterofmalt.com/x/"}])


class RedirectsTest(unittest.TestCase):
    def test_title_slug_matches_the_typogrified_build(self):
        self.assertEqual(title_slug("Mars The Y.A. #1 Blended Malt Whisky"), "mars-the-ya1-blended-malt-whisky")
        self.assertEqual(title_slug("Benriach The Smoky Twelve Single Malt Whisky"),
                         "benriach-the-smoky-twelve-single-malt-whisky")

    def test_seed_maps_filename_slug_to_title_slug_only_when_different(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "D").mkdir()
            (root / "D" / "Same Name.md").write_text("Title: Same Name\n")
            (root / "D" / "Short.md").write_text("Title: Longer Title\n")
            (root / "_home.md").write_text("Title: Home\n")
            self.assertEqual(seed_pairs(root), [("short", "longer-title")])

    def test_add_pairs_is_idempotent_and_appends_repoints(self):
        with TemporaryDirectory() as directory:
            csv = Path(directory) / "redirects.csv"
            self.assertEqual(add_pairs([("a", "b")], csv), 1)
            self.assertEqual(add_pairs([("a", "b")], csv), 0)
            self.assertEqual(add_pairs([("a", "c")], csv), 1)
            self.assertEqual(dict(read_pairs(csv)), {"a": "c"})

    def test_resolve_follows_chains_and_stops_on_loops(self):
        live = {"c": "page-c"}
        self.assertEqual(resolve("a", {"a": "b", "b": "c"}, live), "page-c")
        self.assertIsNone(resolve("a", {"a": "b", "b": "a"}, live))
        self.assertIsNone(resolve("a", {"a": "gone"}, live))


ARTICLE = "Title: Benriach The Smoky Twelve Single Malt Whisky\nSummary: x\n\nBody.\n"


class PublishTest(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.content = self.root / "Whisky"
        (self.content / "Benriach").mkdir(parents=True)
        self.csv = self.root / "redirects.csv"

    def tearDown(self):
        self.directory.cleanup()

    def write(self, name, title, extra=""):
        path = self.content / "Benriach" / name
        path.write_text(f"Title: {title}\n{extra}\n", encoding="utf-8")
        return path

    def test_legacy_key_matches_the_product_folder(self):
        path = self.write("Benriach The Smoky Twelve.md", "Benriach The Smoky Twelve Single Malt Whisky",
                          "Bottle_size: 70cl")
        self.assertEqual(legacy_key(path), "benriach/700-n12-smoky")

    def test_replaces_every_legacy_page_for_the_bottle_and_records_redirects(self):
        short = self.write("Benriach Smoky 12.md", "Benriach The Smoky Twelve")
        other = self.write("Benriach The Smoky Ten Single Malt Whisky.md", "Benriach The Smoky Ten Single Malt Whisky")
        self.assertEqual(publish("benriach/700-n12-smoky", ARTICLE, self.content, self.csv), ARTICLE)
        self.assertFalse(short.exists())
        self.assertTrue(other.exists())
        self.assertEqual(dict(read_pairs(self.csv)), {
            "benriach-smoky-12": "benriach-the-smoky-twelve-single-malt-whisky",
            "benriach-the-smoky-twelve": "benriach-the-smoky-twelve-single-malt-whisky",
        })

    def test_same_url_needs_no_redirect(self):
        self.write("Benriach The Smoky Twelve Single Malt Whisky.md", "Benriach The Smoky Twelve Single Malt Whisky")
        publish("benriach/700-n12-smoky", ARTICLE, self.content, self.csv)
        self.assertEqual(read_pairs(self.csv), [])

    def test_refuses_to_take_an_unrelated_pages_url(self):
        self.write("Something.md", "Benriach The Smoky Twelve Single Malt Whisky", "Bottle_size: 50cl")
        with self.assertRaisesRegex(ValueError, "already used"):
            publish("benriach/700-n12-smoky", ARTICLE, self.content, self.csv)


if __name__ == "__main__":
    unittest.main()
