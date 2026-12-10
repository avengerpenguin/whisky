import io
import json
import os
from unittest.mock import patch

import pytest

with patch.dict(os.environ, {"OPENAI_API_KEY": "test"}):
    from generation import generator

from langchain_core.runnables import RunnableLambda
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph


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

    async def test_plain_model_writes_only_final_response(self):
        model = RunnableLambda(lambda prompt: AIMessage(content="Plain article"))
        spec = json.dumps({"prompt": "test", "mcp_config": None})
        with (patch.object(generator, "MODEL", model),
              patch("sys.stdin", io.StringIO(spec)),
              patch("sys.stdout", new_callable=io.StringIO) as stdout):
            await generator.main()
        assert stdout.getvalue() == "Plain article\n"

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
            return {"messages": [AIMessage(content="Final article")]}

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
        assert stdout.getvalue() == "Final article\n"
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