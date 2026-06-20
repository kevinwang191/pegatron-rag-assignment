"""Request and response Pydantic schemas."""

# from pydantic import BaseModel
#
# class UploadResponse(BaseModel):
#     doc_id: str
#     pages: int
#     chunks: int
#
# class ChatRequest(BaseModel):
#     doc_id: str
#     question: str
#     mode: str = "qa"
#
# class SourceChunk(BaseModel):
#     text: str
#     page: int
#
# class ChatResponse(BaseModel):
#     answer: str
#     sources: list[SourceChunk]
