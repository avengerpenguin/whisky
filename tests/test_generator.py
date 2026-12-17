import io
import json
import os
from unittest.mock import patch

import pytest

with patch.dict(os.environ, {"LITELLM_MASTER_KEY": "test"}):
    from generation import generator

from langchain_core.runnables import RunnableLambda
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph


ARTICLE = "Title: Example\nCountry: Multinational\nStyle: Blended malt whisky\nTags: [[Example]]\n\nReview."
DIRECT_ARTICLE = "Buy_url: https://www.masterofmalt.com/whiskies/exact-bottle/\n" + ARTICLE
TRACKING_ARTICLE = "Buy_url: https://go.adt253.net/t/t?as=2141145750\n" + ARTICLE


@pytest.mark.parametrize(("country", "style", "tags"), [
    ("Scotland", "Blended malt whisky", "[[Scotch]]; [[Blended malt]]"),
    ("Japan", "Single malt whisky", "[[Japanese]]; [[Single malt]]"),
    ("Ireland", "Single pot still whiskey", "[[Irish]]"),
    ("United States", "Single malt whiskey", "[[Single malt]]"),
    ("Multinational", "Blended malt whisky", "[[Blended malt]]"),
])
def test_accepts_consistent_buyer_metadata(country, style, tags):
    output = f"Title: Example\nCountry: {country}\nStyle: {style}\nTags: {tags}\n\nBody."
    assert generator.buyer_metadata_problem(output) is None


@pytest.mark.parametrize(("frontmatter", "problem"), [
    ("Style: Blended whisky", "missing or empty Country"),
    ("Country: Unknown\nStyle: Blended whisky", "Country: Unknown must be resolved"),
    ("Country: Scotland\nStyle: uNkNoWn", "Style: Unknown must be resolved"),
    ("Country: Japan\nStyle:", "missing or empty Style"),
    ("Country: Japan\ncountry: Unknown\nStyle: Blended whisky", "duplicate Country"),
    ("Country: Multinational\nStyle: Blended whisky\nTags: [[Japanese whisky]]", "conflicts with Country"),
    ("Country: Japan\nStyle: Blended whisky\nTags: [[Japanese]], [[Scotch]]", "conflicts with Country"),
    ("Country: Japan\nStyle: Blended whisky\nTags: [[Example]]", "requires the Japanese buyer tag"),
    ("Country: Taiwan\nStyle: Single malt whisky\nTags: [[Example]]", "requires the Single malt buyer tag"),
    ("Country: Multinational\nStyle: Blended malt whisky\nTags: [[Single malt]]", "conflicts with Style"),
    ("Country: Scotland\nStyle: Blend of single malts\nTags: [[Scotch]]", "canonical single malt Style"),
    ("Country: Scotland\nStyle: Single malt Scotch whisky\nTags: [[Scotch]]", "canonical single malt Style"),
])
def test_rejects_inconsistent_buyer_metadata(frontmatter, problem):
    # A field in the body must never satisfy the frontmatter contract.
    output = f"Title: Example\n{frontmatter}\n\nCountry: Japan\nStyle: Single malt whisky"
    assert problem in generator.buyer_metadata_problem(output)


@pytest.mark.asyncio
class TestGenerator:
    async def test_streams_progress_without_contaminating_final_output(self):
        events = [
            {"event": "on_chain_start", "run_id": "root", "data": {}},
            {"event": "on_chat_model_stream", "run_id": "model", "data": {
                "chunk": AIMessageChunk(content="", additional_kwargs={"reasoning_content": "Thinking..."})}},
            {"event": "on_chat_model_end", "run_id": "model", "data": {
                "output": AIMessage(content="Searching", tool_calls=[
                    {"name": "search", "args": {"query": "whisky"}, "id": "1"}])}},
            {"event": "on_tool_start", "run_id": "tool", "name": "search", "data": {"input": {"query": "whisky"}}},
            {"event": "on_tool_end", "run_id": "tool", "name": "search", "data": {"output": "found"}},
            {"event": "on_chain_end", "run_id": "root", "data": {"output": "Final article"}},
        ]

        class Runner:
            async def astream_events(self, prompt, version):
                for event in events:
                    yield event

        with patch("sys.stderr", new_callable=io.StringIO) as stderr:
            result = await generator.run_with_progress(Runner(), "prompt")
        assert result == "Final article"
        assert "Thinking..." in stderr.getvalue()
        assert "Searching" in stderr.getvalue()
        assert "whisky" in stderr.getvalue()
        assert "found" in stderr.getvalue()
        assert "Final article" not in stderr.getvalue()

    @pytest.mark.parametrize(("response", "expected"), [
        (ARTICLE, ARTICLE),
        (DIRECT_ARTICLE, DIRECT_ARTICLE),
        (TRACKING_ARTICLE, "NEEDS_REVIEW: Buy_url must use https://www.masterofmalt.com/ (no tracking links)"),
        ("Title: Example\nStyle: Blended whisky", "NEEDS_REVIEW: missing or empty Country metadata"),
        (ARTICLE.replace("Multinational", "Unknown"), "NEEDS_REVIEW: Country: Unknown must be resolved before publication"),
        ("NEEDS_REVIEW: uncertain release", "NEEDS_REVIEW: uncertain release"),
    ])
    async def test_plain_model_writes_only_final_response(self, response, expected):
        model = RunnableLambda(lambda prompt: AIMessage(content=response))
        spec = json.dumps({"prompt": "test", "mcp_config": None})
        with (patch.object(generator, "MODEL", model),
              patch("sys.stdin", io.StringIO(spec)),
              patch("sys.stdout", new_callable=io.StringIO) as stdout):
            await generator.main()
        assert stdout.getvalue() == f"{expected}\n"

    async def test_agent_streams_graph_updates_and_returns_final_message(self):
        class Adapter:
            def __init__(self, servers):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                pass

            async def list_tools(self):
                return []

        @tool
        def lookup(query: str) -> str:
            """Look up a whisky."""
            return "found"

        def model(state):
            lookup.invoke({"query": "whisky"})
            return {"messages": [AIMessage(content=ARTICLE)]}

        graph = StateGraph(MessagesState)
        graph.add_node("model", model)
        graph.add_edge(START, "model")
        graph.add_edge("model", END)
        with (patch.object(generator, "MCPAdapter", Adapter),
              patch.object(generator, "create_agent", return_value=graph.compile()),
              patch("sys.stdin", io.StringIO(json.dumps({"prompt": "test", "mcp_config": {"test": {}}}))),
              patch("sys.stderr", new_callable=io.StringIO) as stderr,
              patch("sys.stdout", new_callable=io.StringIO) as stdout):
            await generator.main()
        assert stdout.getvalue() == f"{ARTICLE}\n"
        assert "[tool lookup] input:" in stderr.getvalue()
        assert "[tool lookup] output: found" in stderr.getvalue()

    async def test_expands_mcp_command_args_and_env_at_runtime(self):
        config = {
            "remote": {
                "command": "npx ${TEST_COMMAND_TOKEN}",
                "transport": "stdio",
                "args": ["literal", "https://example.test/?key=${TEST_ARG_TOKEN}", "$UNDEFINED_TEST_ARG"],
                "env": {"TOKEN": "prefix-$TEST_ENV_TOKEN"},
            },
            "other": {"command": "python", "args": ["-m", "server"]},
            "http": {"url": "https://example.test/mcp/",
                     "headers": {"Authorization": "Bearer ${TEST_ARG_TOKEN}"}},
        }
        received = []

        class Adapter:
            def __init__(self, servers):
                received.append(servers)

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                pass

            async def list_tools(self):
                return []

        agent = RunnableLambda(lambda state: {"messages": ["done"]})
        with (patch.dict(os.environ, {"TEST_COMMAND_TOKEN": "command-value",
                                     "TEST_ENV_TOKEN": "env-value",
                                     "TEST_ARG_TOKEN": "arg-value"}),
              patch.object(generator, "MCPAdapter", Adapter),
              patch.object(generator, "create_agent", return_value=agent),
              patch("sys.stdin", io.StringIO(json.dumps({"prompt": "test", "mcp_config": config}))),
              patch("sys.stdout", new_callable=io.StringIO)):
            await generator.main()

        assert received[0]["mcpServers"]["remote"] == {
            "command": "npx command-value",
            "args": ["literal", "https://example.test/?key=arg-value", "$UNDEFINED_TEST_ARG"],
            "env": {"TOKEN": "prefix-env-value"},
        }
        assert received[0]["mcpServers"]["other"]["command"] == "python"
        assert received[0]["mcpServers"]["http"] == {
            "url": "https://example.test/mcp/",
            "headers": {"Authorization": "Bearer arg-value"},
        }
        assert config["remote"]["command"] == "npx ${TEST_COMMAND_TOKEN}"
        assert config["remote"]["args"][1].endswith("${TEST_ARG_TOKEN}")
        assert config["http"]["headers"]["Authorization"] == "Bearer ${TEST_ARG_TOKEN}"