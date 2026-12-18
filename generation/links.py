import os
from pathlib import Path
from textwrap import dedent

from langchain.agents import create_agent
from langchain.agents.middleware import ToolErrorMiddleware
from langchain_core.messages import HumanMessage, SystemMessage
from langchain.mcp import MCPAdapter
from langchain_openai import ChatOpenAI
import sys

from pydantic import BaseModel
from .schema import Builder
from .products import Product


def on_error(exc: Exception, request) -> str:
    """Return tool failures to the agent instead of crashing (no generator.py dependency)."""
    message = f"`{request.tool_call['name']}` failed with {type(exc).__name__}: {exc}"
    print(f"WARNING: Tool failure: {message}", file=sys.stderr)
    return message


def local_host() -> str:
    """Host for services on Ross's machine: host.docker.internal inside Docker, else localhost."""
    return "host.docker.internal" if Path("/.dockerenv").exists() else "localhost"


MODEL = ChatOpenAI(
    base_url=f"http://{local_host()}:5276/v1",
    api_key="dummy",
    model="Chungulus/Qwen4-35B-A3B-Uncensored-MLX-4bit",
    streaming=True,
    stream_usage=True,
    stream_chunk_timeout=900,
    timeout=900,
    max_tokens=64000,
)


class WebLinks(BaseModel):
    urls: list[str]


class Researcher(Builder[Product, WebLinks]):
    async def build(self, input: Product) -> WebLinks:
        research_agent = create_agent(
            model=MODEL,
            tools=await MCPAdapter({
                "mcpServers": {
                    "tavily-remote-mcp": {
                        "url": "https://mcp.tavily.com/mcp/",
                        "headers": {
                            # MCPAdapter does not expand ${VAR}; pass the real key.
                            "Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}",
                        },
                    },
                },
            }).list_tools(),
            middleware=[ToolErrorMiddleware(on_error)],
            response_format=WebLinks,
        )

        messages = [
            SystemMessage(
                content=dedent(
                    """\
                    Use search tools to look up the given whisky on various websites.
                    Aim to get pages that describe the whisky well, such as tasting notes.
                    Avoid pages about similar products that are not the same.
                    Check that the year and edition match.
                    Return a list of URLs for our research team.
                    """
                )
            ),
            HumanMessage(content=input.model_dump_json()),
        ]

        result = await research_agent.ainvoke({"messages": messages})
        return result["structured_response"]



if __name__ == "__main__":
    # Run through generation.research_group, which renders the markdown for a bottle folder.
    raise SystemExit("use: python3 -m generation.research_group 01-Products/<match-key-slug>")

