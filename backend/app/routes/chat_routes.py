"""Chat and question-answering routes."""

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    AskRequest,
    AskResponse,
    SourceChunkResponse,
    SummaryRequest,
    SummaryResponse,
)
from app.services.rag_service import (
    RagGenerationError,
    RagService,
    RagValidationError,
)
from app.services.summary_service import (
    SummaryGenerationError,
    SummaryService,
    SummaryValidationError,
)
from app.services.vector_store_service import CollectionNotFoundError

router = APIRouter(tags=["chat"])


@router.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest) -> AskResponse:
    """Answer a question using retrieved document context."""
    rag_service = RagService()
    try:
        result = rag_service.ask(
            document_id=request.document_id,
            question=request.question,
            top_k=request.top_k,
        )
    except RagValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except CollectionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RagGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return AskResponse(
        answer=result.answer,
        sources=[
            SourceChunkResponse(
                chunk_id=source.chunk_id,
                page_number=source.page_number,
                chunk_index=source.chunk_index,
                text_preview=source.text_preview,
                distance=source.distance,
            )
            for source in result.sources
        ],
    )


@router.post("/summary", response_model=SummaryResponse)
def summarize_document(request: SummaryRequest) -> SummaryResponse:
    """Generate a map-reduce summary for an indexed document."""
    summary_service = SummaryService()
    try:
        result = summary_service.summarize(document_id=request.document_id)
    except SummaryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except CollectionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except SummaryGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return SummaryResponse(
        summary=result.summary,
        method=result.method,
        chunks_used=result.chunks_used,
    )
