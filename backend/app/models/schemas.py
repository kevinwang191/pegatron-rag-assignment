"""Request and response Pydantic schemas."""

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    pages_extracted: int
    chunks_created: int
    status: str = Field(default="indexed")
