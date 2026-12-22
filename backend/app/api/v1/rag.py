from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.rag.service import RAGService
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse

router = APIRouter(prefix="/rag", tags=["RAG Search"])


@router.post(
    "/query",
    response_model=RAGQueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute baseline dense RAG search query",
    description="Embeds user query, retrieves top_k nearest chunk vectors from workspace ChromaDB collection, formats context, and generates answer via configured LLM provider.",
)
async def query_rag(
    request: RAGQueryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RAGQueryResponse:
    rag_service = RAGService(db_session=db)
    return await rag_service.execute_query(request, current_user)
