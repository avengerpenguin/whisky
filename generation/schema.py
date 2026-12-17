from typing import TypeVar, Protocol, Generator, Iterator

from pydantic import BaseModel

T = TypeVar("T")
U = TypeVar("U")
T_co = TypeVar('T_co', covariant=True)
U_co = TypeVar('U_co', covariant=True)

Input = TypeVar("Input", contravariant=True)
Output = TypeVar("Output", covariant=True)

class Source(Protocol[Output]):
    async def run(self) -> Iterator[Output]: ...


class Builder(Protocol[Input, Output]):
    async def build(self, input: Input) -> Output: ...


class PydanticSource(Source[BaseModel]):
    async def run(self) -> Iterator[BaseModel]: ...


class GenerationSpec(BaseModel):
    prompt: str
    mcp_config: dict[str, dict] | None


class GenerationResult(BaseModel):
    spec: GenerationSpec
    output: str
    error: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.error is None


class GenerationBatch(BaseModel):
    specs: list[GenerationSpec]
    results: list[GenerationResult] = []
