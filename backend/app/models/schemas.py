"""Request and response Pydantic schemas."""

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    pages_extracted: int
    chunks_created: int
    status: str = Field(default="indexed")


class AskRequest(BaseModel):
    document_id: str
    question: str
    top_k: int = Field(default=5, ge=1)


class SourceChunkResponse(BaseModel):
    chunk_id: str
    page_number: int
    chunk_index: int
    text_preview: str
    distance: float | None = None


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceChunkResponse]
