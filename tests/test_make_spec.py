import json
import subprocess
import sys


def test_tavily_uses_header_placeholder():
    result = subprocess.run(
        [sys.executable, "-m", "generation.make_spec"],
        input="Title: Example\n", text=True, capture_output=True, check=True,
    )
    tavily = json.loads(result.stdout)["mcp_config"]["tavily-remote-mcp"]
    assert tavily == {
        "url": "https://mcp.tavily.com/mcp/",
        "headers": {"Authorization": "Bearer ${TAVILY_API_KEY}"},
    }


def test_prompt_delimits_stub_and_supplies_canonical_terms():
    result = subprocess.run(
        [sys.executable, "-m", "generation.make_spec"],
        input="Title: Example\nSKU: 1234\n", text=True, capture_output=True, check=True,
    )
    prompt = json.loads(result.stdout)["prompt"]
    assert prompt.endswith("<stub>\nTitle: Example\nSKU: 1234\n</stub>\n")
    assert "\nCanonical flavour terms: almond; apple; black pepper; black tea;" in prompt
    assert "[peat smoke]({tag}peat smoke)" in prompt
    assert "Use {tag} links only for exact terms declared in this review's Tags," in prompt
    assert "Use spaces, not percent escapes" in prompt
    assert "NEEDS_REVIEW: <short reason>" in prompt
    assert prompt.count("https://") == 1
    assert "beginning https://www.masterofmalt.com/ that you have checked" in prompt
    assert "against the exact bottle (SKU or EAN where available" in prompt
    assert "If no exact direct product page can be verified, omit Buy_url." in prompt


def test_prompt_uses_direct_lookup_hint_from_legacy_stub():
    product = "https://www.masterofmalt.com/whiskies/distillery/distillery-whisky/"
    tracker = f"https://go.adt253.net/t/t?as=2061609749&url={product}?&sku=1234"
    for input_url, expected in ((tracker, product), (product, product), ("https://adtr.co/short", None)):
        result = subprocess.run(
            [sys.executable, "-m", "generation.make_spec"],
            input=f"Title: Example\nBuy_url: {input_url}\nSKU: 1234\n\nResearch stub.\n",
            text=True, capture_output=True, check=True,
        )
        stub = json.loads(result.stdout)["prompt"].split("<stub>\n", 1)[1]
        candidate = f"Buy_url: {expected}\n" if expected else ""
        assert stub == f"Title: Example\n{candidate}SKU: 1234\n\nResearch stub.\n</stub>\n"


def test_prompt_requires_verified_buyer_taxonomy_metadata():
    result = subprocess.run(
        [sys.executable, "-m", "generation.make_spec"],
        input="Title: Example\n", text=True, capture_output=True, check=True,
    )
    prompt = json.loads(result.stdout)["prompt"]
    assert "Required nonempty fields: Title, Summary, Country, Style, Tags" in prompt
    assert "Verify Country and Style for the exact release" in prompt
    assert "Master of Malt's product breadcrumbs or country/style listing" in " ".join(prompt.split())
    assert "not proof of where every component was distilled" in prompt
    assert "`Country: Multinational` only when the exact release" in prompt
    assert "Do not use Unknown for Country or Style" in prompt
    assert "cannot be verified, return only NEEDS_REVIEW" in prompt
    assert "`Style: Single malt whisky` or `Style: Single malt whiskey`" in prompt
    assert "single malt, regardless of origin" in prompt
    assert "classify the blend as single malt even if it contains single malts" in prompt
    assert "`[[Scotch]]` for Country: Scotland" in prompt
    assert "`[[Japanese]]` for Country: Japan" in " ".join(prompt.split())
    assert "`[[Irish]]` for Country: Ireland" in prompt
    assert "Include `[[Single malt]]` for either canonical single malt style" in prompt
