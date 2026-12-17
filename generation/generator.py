import asyncio
import json
import os
import re
import sys
import traceback
from contextlib import AsyncExitStack

from langchain.agents import create_agent
from langchain.agents.middleware import ToolErrorMiddleware
from langchain.mcp import MCPAdapter
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import Runnable, RunnableLambda
from langchain_openai import ChatOpenAI
from langgraph.prebuilt.tool_node import ToolCallRequest
from buyer_metadata import buyer_problems

from .buy_urls import buy_url_problem
from .schema import GenerationSpec

MODEL = ChatOpenAI(
        base_url="http://localhost:4000/v1",
        # base_url="http://localhost:5276/v1",
        api_key=os.environ["LITELLM_MASTER_KEY"],
        model="gpt-6.1-terra",
        streaming=True,
        stream_usage=True,
        stream_chunk_timeout=900,
        timeout=900,
        max_tokens=64000,
    )


METADATA_LINE = re.compile(r"^([A-Za-z][\w-]*):\s*(.*)$")
WIKILINK = re.compile(r"\[\[([^\]]+)\]\]")


def buyer_metadata_problem(review):
    """Check frontmatter consistency, not the factual accuracy of the research."""
    metadata = {}
    for line in review.lstrip("\ufeff").splitlines():
        match = METADATA_LINE.fullmatch(line)
        if not match:
            break
        field, value = match.groups()
        field = field.casefold()
        if field in {"country", "style", "tags", "buy_url"}:
            if field in metadata:
                name = "Buy_url" if field == "buy_url" else field.title()
                return f"duplicate {name} metadata"
            metadata[field] = value.strip()

    if buy_url := metadata.get("buy_url"):
        if problem := buy_url_problem(buy_url):
            return problem

    return next(buyer_problems(
        metadata.get("country"), metadata.get("style"),
        WIKILINK.findall(metadata.get("tags", "")), generated=True,
    ), None)


async def run_with_progress(runner, prompt):
    root_id = None
    result = None
    async for event in runner.astream_events(prompt, version="v2"):
        kind = event["event"]
        data = event["data"]
        if root_id is None:
            root_id = event["run_id"]

        if kind == "on_chat_model_stream":
            chunk = data["chunk"]
            reasoning = chunk.additional_kwargs.get("reasoning_content")
            if reasoning:
                print(reasoning, end="", file=sys.stderr, flush=True)
            if isinstance(chunk.content, list):
                for block in chunk.content:
                    if isinstance(block, dict) and block.get("type") == "reasoning":
                        print(block.get("reasoning", block.get("text", "")),
                              end="", file=sys.stderr, flush=True)
        elif kind == "on_chat_model_end":
            message = data["output"]
            if getattr(message, "tool_calls", None) and message.text:
                print(f"\n[assistant] {message.text}", file=sys.stderr, flush=True)
        elif kind == "on_tool_start":
            print(f"\n[tool {event['name']}] input: {data.get('input')}",
                  file=sys.stderr, flush=True)
        elif kind == "on_tool_end":
            print(f"[tool {event['name']}] output: {data.get('output')}",
                  file=sys.stderr, flush=True)

        if event["run_id"] == root_id and kind.endswith("_end"):
            result = data["output"]

    if result is None:
        raise RuntimeError("Runner finished without a final response")
    return result

def on_error(exc: Exception, request: ToolCallRequest) -> str | None:
    error_message = f"`{request.tool_call['name']}` failed with {type(exc).__name__}. Full info: {exc}"
    detail = getattr(exc, "body", None) or getattr(exc, "response", None)
    if detail is not None:
        error_message += f" | status={getattr(exc, 'status_code', '?')} body={detail}"
    print(f"WARNING: Tool failure: {error_message}", file=sys.stderr)
    traceback.print_exception(exc, file=sys.stderr)
    return error_message



async def main():
    spec_json = sys.stdin.read()
    spec = GenerationSpec(**json.loads(spec_json))
    async with AsyncExitStack() as stack:
        if spec.mcp_config:
            servers = {
                name: {
                    **{k: v for k, v in server.items() if k != "transport"},
                    **({"command": os.path.expandvars(server["command"])}
                       if "command" in server else {}),
                    **({"args": [os.path.expandvars(arg) for arg in server["args"]]}
                       if "args" in server else {}),
                    **({"headers": {
                        k: os.path.expandvars(v)
                        for k, v in server["headers"].items()
                    }} if "headers" in server else {}),
                    **({"env": {
                        k: os.path.expandvars(v)
                        for k, v in server["env"].items()
                    }} if "env" in server else {}),
                }
                for name, server in spec.mcp_config.items()
            }
            adapter = await stack.enter_async_context(
                MCPAdapter({"mcpServers": servers})
            )
            tools = await adapter.list_tools()
            agent = create_agent(
                model=MODEL,
                tools=tools,
                middleware=[ToolErrorMiddleware(on_error)],
            )

            async def invoke_agent(state):
                return await agent.ainvoke(state)

            runner = (
                    RunnableLambda(lambda prompt: {"messages": [("user", prompt)]})
                    | RunnableLambda(invoke_agent)
                    | RunnableLambda(lambda state: state["messages"][-1])
                    | StrOutputParser()
            )
        else:
            runner = MODEL | StrOutputParser()

        result = await run_with_progress(runner, spec.prompt)
        result = result.lstrip("\ufeff \t\r\n")
        if not result.startswith("NEEDS_REVIEW:"):
            if problem := buyer_metadata_problem(result):
                result = f"NEEDS_REVIEW: {problem}"
        print(result)

if __name__ == '__main__':
    asyncio.run(main())