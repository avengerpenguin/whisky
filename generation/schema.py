from pydantic import BaseModel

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
