import io
import tempfile
from pathlib import Path

from generation.feed_stubs import import_feed, organize_existing


def feed(items):
    return io.BytesIO((
        '<rss xmlns:g="http://base.google.com/ns/1.0"><channel>'
        + items + '</channel></rss>'
    ).encode())


def item(sku="1697", title="Isle Of Skye 8 Year Old Blended Whisky", size="150cl",
         category="Food &gt; Liquor &amp; Spirits &gt; Whisky", brand="Ian Macleod",
         product_type="Whiskies"):
    return f"""<item><g:id>{sku}</g:id><title>{title}</title>
    <g:google_product_category>{category}</g:google_product_category>
    <g:product_type>{product_type}</g:product_type>
    <g:size>{size}</g:size><g:gtin>5010852000030</g:gtin>
    <g:brand>{brand}</g:brand><description>Retailer copy</description>
    <g:image_link>https://example.com/image.jpg</g:image_link>
    <link>https://example.com/buy?a=1&amp;b=2</link></item>"""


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
            assert "Buy_url: https://example.com/buy?a=1&b=2" in text
            assert "Image_url: https://example.com/image.jpg" in text
            path.write_text("editorial work")
            assert import_feed(feed(item()), tmp) == (0, 1)
            assert path.read_text() == "editorial work"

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
        product = item().replace('<g:image_link>https://example.com/image.jpg</g:image_link>', '')
        product = product.replace('<link>https://example.com/buy?a=1&amp;b=2</link>', '')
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

