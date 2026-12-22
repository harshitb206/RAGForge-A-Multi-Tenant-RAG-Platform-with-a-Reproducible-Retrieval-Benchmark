from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.workspaces import router as workspaces_router
from app.api.v1.documents import router as documents_router
from app.api.v1.rag import router as rag_router
from app.api.v1.conversations import router as conversations_router
from app.api.v1.chat import router as chat_router
from app.api.v1.evaluation import router as evaluation_router
from app.api.v1.api_keys import router as api_keys_router
from app.api.v1.collections import router as collections_router
from app.api.v1.saved_searches import router as saved_searches_router
from app.api.v1.search_history import router as search_history_router
from app.api.v1.feedback import router as feedback_router
from app.api.v1.experiments import router as experiments_router
from app.api.v1.research import router as research_router
from app.api.v1.analytics import router as analytics_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth_router)
api_v1_router.include_router(workspaces_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(rag_router)
api_v1_router.include_router(conversations_router)
api_v1_router.include_router(chat_router)
api_v1_router.include_router(evaluation_router)
api_v1_router.include_router(api_keys_router)
api_v1_router.include_router(collections_router)
api_v1_router.include_router(saved_searches_router)
api_v1_router.include_router(search_history_router)
api_v1_router.include_router(feedback_router)
api_v1_router.include_router(experiments_router)
api_v1_router.include_router(research_router)
api_v1_router.include_router(analytics_router)
