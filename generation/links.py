import asyncio
import json
import sys
from textwrap import dedent

import requests
from langchain.agents import create_agent
from langchain.agents.middleware import ToolErrorMiddleware
from langchain_core.messages import HumanMessage, SystemMessage
from langchain.mcp import MCPAdapter
from langchain_openai import ChatOpenAI
from pydantic import BaseModel
from .generator import on_error
from .schema import Builder
from .products import Product

MODEL = ChatOpenAI(
    base_url="http://localhost:5276/v1",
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
                            "Authorization": "Bearer ${TAVILY_API_KEY}",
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



async def main() -> None:
    product = Product(**json.load(sys.stdin))
    web_links = await Researcher().build(product)

    print(
        dedent(
            f"""\
            Title: {product.name}
            Distillery: {product.distillery}
            Country: {
                product.country + " - " + product.region
                if product.region
                else product.country
            }
            Style: {product.style}
            Buy_retailer: {product.brand}
            Buy_url: {product.buy_url}
            Image_url: {product.buy_url}

            """
        )
        + "\n".join(
            dedent(
                f"""\
                ## URL: {url}

                {requests.get(url, timeout=30).text}
                """
            )
            for url in web_links.urls
        )
    )


if __name__ == "__main__":
    asyncio.run(main())

