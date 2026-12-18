import json
import sys
from textwrap import dedent
from typing import Literal

from fastmcp.cli.deploy import output
from langchain.agents import create_agent
from langchain.agents.middleware import ToolErrorMiddleware
from langchain.mcp import MCPAdapter
from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from mcp.server.mcpserver import UserMessage
from pydantic import BaseModel, Field
from pydantic_core.core_schema import IncExDictOrElseSerSchema
from .generator import on_error
from .schema import Builder
from .products import Product
from .links import WebLinks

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



class Notes(BaseModel):
    description: str = Field(description="A general description of the whisky accordingly to this site")
    nose: str = Field(description="Description the site gives for the nose or aroma of the whisky")
    taste: str = Field(description="Description the site gives for the taste of teh whisky")
    finish: str = Field(description="Description the site gives for the flavours on the finish after sipping the whisky")


class Product(BaseModel):
    name: str
    distillery: str = Field(description="Distillery that made the whisky")
    country: Literal["Scotch", "Japanese", "Irish", "American", "World"]
    region: Literal["Speyside", "Highland", "Lowland", "Islay", "Campbeltown"] | None = Field(description="If from Scotland, set to one of Speyside, Highland, Lowland, Islay, or Campbeltown, otherwise leave null")
    buy_url: str
    image_url: str
    notes: Notes


class Researcher(Builder[str, str]):
    async def build(self, str) -> str:
        messages = [
            SystemMessage(content=dedent("""\
            You will be given a research document starting with metadata about a 
            whisky product followed by a dump of information related to that product
            from various websites.
            
            Use the information to generate a unified profile and tasting notes
            for the whisky.
            
            Response should follow:
            {
                "name": "<whisky name>",
                "distillery": "<disillery/producer>",
                "country": One of "Scotch", "Japanese", "Irish", "American", "World",
                "region": null if Scotland otherwise e.g. "Speyside" (only use the 5 named regions)
                "notes": {
                    "description": "<description>",
                    "nose": "<notes for the aromas on the nose>",
                    "taste": "<flavours when drinking the whisky>",
                    "finish": "<tasting notes for the finish after drinking"
                }
            }

            Write the notes part in a prose style. Example:

            {
                "description": "This seven-year-old Highland single malt was distilled in 2015 and bottled by The Vintage Malt Whisky Co. for its Cooper’s Choice range. Cask 1203 was matured in American oak and finished in a ruby Port cask. The 70cl bottling is 54.5% ABV.",
                "nose": "[cinnamon]({tag}cinnamon) and raisin-like [dried fruit]({tag}dried fruit) sit alongside stewed red fruit, with [honey]({tag}honey) and a floral touch of [malt]({tag}malt).",
                "taste": "Red [apple]({tag}apple) and plum-like [stone fruit]({tag}stone fruit) meet marmalade-like [orange]({tag}orange), [vanilla]({tag}vanilla) and [dark chocolate]({tag}dark chocolate).", 
                "finish": "[ginger]({tag}ginger) and [cinnamon]({tag}cinnamon) carry through into a sweet, fruit-studded flapjack note, with [dried fruit]({tag}dried fruit).", 
            }            
            """)),
            UserMessage(input.model_dump_json()),
        ]
        product_full: Product = await MODEL.ainvoke(messages)

        return dedent("""\
        
        """)



if __name__ == "__main__":
    research_stub = sys.stdin.read()
    print(Researcher().build(research_stub))
