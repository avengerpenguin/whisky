import io
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from generation.feed_stubs import import_feed, organize_existing


PRODUCT_URL = "https://www.masterofmalt.com/whiskies/isle-of-skye/isle-of-skye-8-year-old-whisky/"
LEGACY_LINK = (
    f"https://go.adt253.net/t/t?as=2061609749&url={PRODUCT_URL}?"
    "&countryCodeShort=GB&currencyCode=GBP&sku=1697"
)


def feed(items):
    return io.BytesIO((
        '<rss xmlns:g="http://base.google.com/ns/1.0"><channel>'
        + items + '</channel></rss>'
    ).encode())


def item(sku="1697", title="Isle Of Skye 8 Year Old Blended Whisky", size="150cl",
         category="Food &gt; Liquor &amp; Spirits &gt; Whisky", brand="Ian Macleod",
         product_type="Whiskies", link=LEGACY_LINK):
    link_xml = f"<link>{escape(link)}</link>" if link else ""
    return f"""<item><g:id>{sku}</g:id><title>{title}</title>
    <g:google_product_category>{category}</g:google_product_category>
    <g:product_type>{product_type}</g:product_type>
    <g:size>{size}</g:size><g:gtin>5010852000030</g:gtin>
    <g:brand>{brand}</g:brand><description>Retailer copy</description>
    <g:image_link>https://example.com/image.jpg</g:image_link>
    {link_xml}</item>"""


class TestFeedStubs:
    def test_stub_and_existing_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            assert import_feed(feed(item()), tmp) == (1, 0)
            path = Path(tmp) / "Ian Macleod" / "Isle Of Skye 8 Year Old Blended Whisky.md"
            text = path.read_text()
            assert "Feed_gtin: 5010852000030" in text
            assert "Feed_size: 150cl" in text
            assert "Retailer copy" not in text
            assert "Buy_retailer: Master of Malt" in text
            assert f"Buy_url: {PRODUCT_URL}\n" in text
            assert "go.adt253.net" not in text
            assert "Image_url: https://example.com/image.jpg" in text
            path.write_text("editorial work")
            assert import_feed(feed(item()), tmp) == (0, 1)
            assert path.read_text() == "editorial work"

    def test_direct_feed_links_are_preserved(self, tmp_path):
        url = f"{PRODUCT_URL}?countryCodeShort=GB&sku=1697"
        assert import_feed(feed(item(link=url)), tmp_path) == (1, 0)
        stub = next(tmp_path.rglob("*.md"))
        assert f"Buy_url: {url}\n" in stub.read_text()

    def test_invalid_feed_links_are_omitted(self, tmp_path):
        bad_links = [
            "https://example.com/product/",
            LEGACY_LINK.replace("www.masterofmalt.com", "www.masterofmalt.com.example.com"),
            LEGACY_LINK + f"&url={PRODUCT_URL}",
        ]
        products = "".join(item(title=f"Whisky {i}", link=url) for i, url in enumerate(bad_links))
        assert import_feed(feed(products), tmp_path) == (len(bad_links), 0)
        assert all("Buy_url:" not in p.read_text() for p in tmp_path.rglob("*.md"))

    def test_rejects_non_bottles_and_bad_ids(self):
        products = [item(title="Whisky Gift Set"), item(title="Whisky 3 x 5cl"),
                    item(title="Whisky Liqueur"), item(size="5cl"),
                    item(size=""), item(category="Food &gt; Gin"), item(sku="../bad"),
                    item(product_type="Gin"), item(product_type="")]
        with tempfile.TemporaryDirectory() as tmp:
            assert import_feed(feed(''.join(products)), tmp) == (0, len(products))
            assert list(Path(tmp).iterdir()) == []

    def test_unsafe_titles_and_collisions(self):
        products = [item(title="../Escape Whisky"), item(title="A/B Whisky"),
                    item(title="Same Whisky"), item(sku="42", title="Same Whisky")]
        with tempfile.TemporaryDirectory() as tmp:
            assert import_feed(feed(''.join(products)), tmp) == (1, 3)
            assert [p.name for p in (Path(tmp) / "Ian Macleod").iterdir()] == ["Same Whisky.md"]

    def test_missing_links_are_omitted(self):
        product = item(link="").replace('<g:image_link>https://example.com/image.jpg</g:image_link>', '')
        with tempfile.TemporaryDirectory() as tmp:
            import_feed(feed(product), tmp)
            text = (Path(tmp) / "Ian Macleod" / "Isle Of Skye 8 Year Old Blended Whisky.md").read_text()
            assert "Image_url:" not in text
            assert "Buy_url:" not in text

    def test_missing_and_unsafe_brands(self):
        products = [item(brand=""), item(brand="../escape"), item(brand="."),
                    item(brand="A/B")]
        with tempfile.TemporaryDirectory() as tmp:
            assert import_feed(feed(''.join(products)), tmp) == (0, 4)
            assert list(Path(tmp).iterdir()) == []

    def test_existing_flat_stub_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Isle Of Skye 8 Year Old Blended Whisky.md"
            path.write_text("editorial work")
            assert import_feed(feed(item()), tmp) == (0, 1)
            assert path.read_text() == "editorial work"
            assert not (Path(tmp) / "Ian Macleod").exists()

    def test_organize_existing_preserves_contents_and_collisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "First.md").write_text("Feed_brand: Ian Macleod\n\nEdited\n")
            (root / "Second.md").write_text("Feed_brand: Ian Macleod\n\nOriginal\n")
            (root / "Unsafe.md").write_text("Feed_brand: ../escape\n")
            (root / "Ian Macleod").mkdir()
            (root / "Ian Macleod" / "Second.md").write_text("Existing")
            assert organize_existing(root) == (1, 2)
            assert (root / "Ian Macleod" / "First.md").read_text() == "Feed_brand: Ian Macleod\n\nEdited\n"
            assert not (root / "First.md").exists()
            assert (root / "Second.md").exists()
            assert (root / "Ian Macleod" / "Second.md").read_text() == "Existing"

