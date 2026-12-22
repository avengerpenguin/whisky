import os
import re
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
    base_url=f"http://{local_host()}:4000/v1",
    api_key=os.environ["LITELLM_MASTER_KEY"],
    # model="mlx-community/Qwen3.8-27B-4bit",
    model="gemma-4-31b-it",
    streaming=True,
    stream_usage=True,
    stream_chunk_timeout=900,
    timeout=900,
    max_tokens=64000,
)


class WebLinks(BaseModel):
    urls: list[str]


ATTEMPTS = 2  # Re-ask once when the model answers in prose instead of the WebLinks tool.
URL = re.compile(r"https?://[^\s<>()\[\]\"'`]+")


def _text(message) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, list):  # Content blocks.
        return " ".join(str(block.get("text", "")) if isinstance(block, dict) else str(block)
                        for block in content)
    return str(content or "")


def links_from_text(text: str) -> WebLinks | None:
    """URLs the model wrote in its reply, in order, without duplicates or trailing punctuation."""
    urls = list(dict.fromkeys(url.rstrip(".,;:!?*") for url in URL.findall(text)))
    return WebLinks(urls=urls) if urls else None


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

        for attempt in range(1, ATTEMPTS + 1):
            result = await research_agent.ainvoke({"messages": messages})
            if result.get("structured_response") is not None:
                return result["structured_response"]
            # The local model sometimes finishes with a prose answer and never
            # calls the WebLinks tool, which leaves structured_response empty.
            reply = _text(result["messages"][-1]) if result.get("messages") else ""
            if links := links_from_text(reply):
                print(f"WARNING: no WebLinks call; using {len(links.urls)} URLs from the reply",
                      file=sys.stderr)
                return links
            print(f"WARNING: attempt {attempt}: no WebLinks call and no URLs in the reply: "
                  f"{reply[:300]!r}", file=sys.stderr)
            messages = result.get("messages", messages) + [HumanMessage(
                content="Return your final list of URLs by calling the WebLinks tool.")]
        raise RuntimeError(f"no research URLs after {ATTEMPTS} attempts")



if __name__ == "__main__":
    # Run through generation.research_group, which renders the markdown for a bottle folder.
    raise SystemExit("use: python3 -m generation.research_group 01-Products/<match-key-slug>")

