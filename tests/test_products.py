import pytest

from generation.products import classify_entry, is_whisky_bottle


def entry(title, product_type="", size="70cl", **extra):
    return {"title": title, "g_product_type": product_type, "g_size": size, **extra}


class TestAcceptsWhiskyBottles:
    @pytest.mark.parametrize("title, product_type", [
        ("Glenfiddich 12 Year Old", "Scotch Whisky > Single Malt > Speyside > Glenfiddich"),
        ("Johnnie Walker Red Label", "Scotch Whisky > Blend > Scotland > Johnnie Walker"),
        ("Jameson Caskmates Stout Edition Blended Whiskey", "Whiskies"),
        ("Smokehead Rum Rebel Single Malt Whisky", "Whiskies"),
        ("Killowen Rum & Raisin Irish Single Malt Whiskey", "Whiskies"),
        ("Teacher's Highland Cream Blended Scotch Whisky", "Scotch Whisky > Blend"),
        ("Johnnie Walker Blenders Batch Rum Cask Finish EXP #8 Whisky", "Scotch Whisky"),
        ("Tomatin French Collection - Cognac Cask Highland Single Malt 2008 Whisky", "Old & Rare"),
        ("Dalmore Cigar Malt Single Malt Whisky", "Whiskies"),
        ("Port Charlotte 10 Year Old", "Scotch Whisky > Single Malt > Islay > Bruichladdich"),
        ("Talisker Port Ruighe", "Whiskies"),
        ("Macallan 12 Year Old Sherry Oak", "Whiskies"),
        # Wine/beer cask finishes are still whisky.
        ("Dalmore Pinot Noir Port Cask Edition 2001", "Scotch Whisky"),
        ("Teeling Small Batch Amber Ale Cask Finish Blended Whiskey", "Whiskies"),
    ])
    def test_whisky_titles_and_categories(self, title, product_type):
        assert is_whisky_bottle(entry(title, product_type))

    def test_whisky_word_in_title_is_enough_without_category(self):
        assert classify_entry(entry("Kavalan Bourbon Single Malt 70cl", "Old & Rare")) == (
            True, "whisky-title"
        )


class TestRejectsNonWhisky:
    @pytest.mark.parametrize("title, product_type", [
        ("Honey & Ginger Liqueur", "Scotch Whisky > Liqueur > The Loch Fyne"),
        ("Arran Gold Cream Liqueur", "Scotch Whisky > Liqueur > Arran"),
        ("Five Farms Irish Whiskey Cream Liqueur", "Spirit Drink > Liqueur"),
        ("Ben Lomond Scottish Gin", "Gin > Scotland"),
        ("Glaswegin Cask Collection Bourbon Cask", "Gin > Scotland > Glaswegin"),
        ("Casa Santana 6 Year Old Batch 2 That Boutique-y Whisky Company", "Rum > Rest of the World"),
        ("Bowmore Gift Set Whisky", "Whiskies"),
        ("Nc'nean Botanical Spirit", "Scotch Whisky"),
        ("Holyrood Crystal Malt New Make Spirit", "New Make Spirit > Scotland"),
        ("Holyrood Made by Edinburgh New Make Spirit", "Scotch Whisky"),
        ("Jack Daniel's Unaged Tennessee Rye Spirit", "Spirit"),
        ("Distillery 291 11 Months Old (That Boutique-y Bourbon Company) Bourbon Spirit", "Spirit"),
        ("Glencairn Whisky Glass 6 Pack", "Glencairn"),
        ("Malt Whisky Yearbook 2024", "1926"),
        ("Glen Moray Classic Gift Pack with 2x Glasses", "Whiskies"),
        ("Highland Park 12 Year Old Gift Pack", "Scotch Whisky"),
    ])
    def test_non_whisky_titles_and_categories(self, title, product_type):
        assert not is_whisky_bottle(entry(title, product_type))

    @pytest.mark.parametrize("size", ["3x5cl", "6x3cl", "6oz", "", "70cl x 2"])
    def test_rejects_multipacks_and_non_bottle_sizes(self, size):
        assert classify_entry(entry("Glenfiddich 12 Year Old", "Whiskies", size=size)) == (
            False, "size-not-single-bottle"
        )

    @pytest.mark.parametrize("size", ["5cl", "4cl"])
    def test_rejects_miniatures_below_bottle_range(self, size):
        assert classify_entry(entry("Glenfiddich 12 Year Old", "Whiskies", size=size)) == (
            False, "size-out-of-range"
        )

    def test_container_category_alone_is_not_evidence(self):
        # "1926" and "Spirits & Liqueurs" hold ports, syrups and everything else.
        assert not is_whisky_bottle(entry("Ramos Pinto Tawny 30 year old Port", "1926"))
        assert not is_whisky_bottle(entry("Giffard Gomme Syrup", "1926"))


class TestWordsThatAreAlsoWhiskyNames:
    # "Book", "Tea" and "Sample" appear in real bottle names; only reject them as merchandise
    # when they are clearly the product type.
    @pytest.mark.parametrize("title", [
        "Laphroaig 34 Year Old - The Ian Hunter Story Book 4: Malt Master Single Malt Whisky",
        "Glenrothes Wemyss Malts - Lime Tea Infusion Single Cask 1997 19 year old Whisky",
        "The Glenlivet 21 Year Old - The Sample Room Collection Single Malt Whisky",
    ])
    def test_bottles_with_merchandise_like_words_are_kept(self, title):
        assert is_whisky_bottle(entry(title, "Scotch Whisky > Single Malt"))

    @pytest.mark.parametrize("title", [
        "eteaket Tomatin Whisky Tea",
        "Sample Set Whisky Tasting 3x3cl",
        "Malt Whisky Yearbook 2019",
    ])
    def test_real_merchandise_still_rejected(self, title):
        assert not is_whisky_bottle(entry(title, "1926"))


class TestCategoryAndTitleInteraction:
    def test_non_whisky_category_vetoes_even_with_whisky_title(self):
        assert classify_entry(entry("Some Whisky 70cl", "Gin > Scotland")) == (
            False, "non-whisky-category:gin"
        )

    def test_spirit_container_category_defers_to_title(self):
        assert is_whisky_bottle(entry("Macallan 18 Year Old", "Spirit Drink > Scotland"))


from generation.products import match_key


class TestMatchKey:
    def test_descriptor_variants_of_one_bottle_share_a_key(self):
        keys = {
            match_key("Benriach", "Benriach The Smoky Twelve", "70cl"),
            match_key("Benriach", "Benriach The Smoky Twelve Single Malt Scotch  12 year old Whisky", "70cl"),
            match_key("Benriach", "Benriach The Smoky Twelve Single Malt Whisky", "70cl"),
            match_key("BenRiach", "BenRiach The Smoky Twelve Speyside Single Malt Scotch Whisky 70cl", "70cl"),
        }
        assert len(keys) == 1

    def test_age_is_part_of_identity(self):
        assert match_key("Tomintoul", "Tomintoul 14 Year Old", "70cl") == match_key(
            "Tomintoul", "Tomintoul Speyside Single Malt Scotch  14 year old Whisky", "70cl")
        assert match_key("Tomintoul", "Tomintoul 14 Year Old", "70cl") != match_key(
            "Tomintoul", "Tomintoul 16 Year Old", "70cl")

    def test_size_is_part_of_identity(self):
        assert match_key("Caol Ila", "Caol Ila 12 Year Old", "70cl") != match_key(
            "Caol Ila", "Caol Ila 12 Year Old 20cl", "20cl")

    def test_number_words_and_digits_agree(self):
        assert match_key("Benriach", "Benriach The Twenty One", "70cl") == match_key(
            "Benriach", "Benriach 21 Year Old", "70cl")

    def test_cask_numbers_separate_bottles(self):
        assert match_key("Bowmore", "Bowmore Single Cask #7028", "70cl") != match_key(
            "Bowmore", "Bowmore Single Cask #7029", "70cl")

    def test_distinct_expressions_do_not_merge(self):
        assert match_key("Caol Ila", "Caol Ila Moch", "70cl") != match_key("Caol Ila", "Caol Ila 12 Year Old", "70cl")
        assert match_key("Redbreast", "Redbreast PX Edition", "70cl") != match_key("Redbreast", "Redbreast 12 Year Old", "70cl")

    def test_no_size_never_matches_sized_bottle(self):
        assert match_key("Lot 40", "Lot 40 Rye", "") != match_key("Lot 40", "Lot 40 Rye", "70cl")


from pathlib import Path

from generation.products import distillery_key, product_dir


class TestProductLayout:
    def test_folder_per_distillery_then_bottle(self):
        assert product_dir(match_key("Benriach", "Benriach The Smoky Twelve", "70cl")) == Path("benriach/700-n12-smoky")

    def test_distillery_spellings_share_a_folder(self):
        assert distillery_key("The Macallan") == distillery_key("Macallan") == "macallan"
        assert distillery_key("Highland Park") == "highland-park"


def test_research_header_pairs_each_retailer_with_its_links():
    from generation.products import Product
    from generation.research_group import render

    listings = [
        Product(name="X 12", distillery="X", brand="Shop A", buy_url="https://a/buy", image_url="https://a/img", size="70cl", gtin="1", match_key="x|700|n12"),
        Product(name="X 12 Whisky", distillery="X", brand="Shop B", buy_url="https://b/buy", image_url="https://b/img", size="70cl", gtin="1", match_key="x|700|n12"),
    ]
    out = render(listings, ["https://notes/x"], fetcher=lambda url: "tasting notes")
    assert "  - Buy_retailer: Shop A\n    Buy_url: https://a/buy\n    Image_url: https://a/img" in out
    assert "  - Buy_retailer: Shop B\n    Buy_url: https://b/buy\n    Image_url: https://b/img" in out
    assert "## URL: https://notes/x\n\ntasting notes" in out
