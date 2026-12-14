from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)


class ChunkRead(BaseModel):
    source: str
    title: str
    content: str
    similarity: float


class SearchResponse(BaseModel):
    found: bool
    chunks: list[ChunkRead]
    note: str
