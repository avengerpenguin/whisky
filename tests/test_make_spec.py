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
    assert "https://" not in prompt