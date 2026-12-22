# Phase 5 — Baseline RAG Engine Architecture

## Overview
Phase 5 introduces the first complete **Baseline Dense RAG Search Engine** in RAGForge. It connects document vector search in ChromaDB with an LLM provider (supporting `mock`, `openai`, and `gemini`) to generate context-grounded answers with source metadata and high-precision latency metrics.

---

## 1. Architecture Flow Diagram

```text
User Question (/search)
  │
  ├── 1. POST /api/v1/rag/query { workspace_id, query, top_k }
  ▼
Workspace Authorization & Validation
  │
  ├── Authenticate JWT & verify workspace membership
  ├── Validate query length (1 <= length <= 1000) & top_k (1 <= top_k <= 10)
  ▼
Dense Vector Retrieval (DenseRetriever)
  │
  ├── Embed query via SentenceTransformers (all-MiniLM-L6-v2)
  ├── Search ChromaDB workspace collection (`ws_<workspace_id_hex>`)
  ├── Fetch top_k nearest neighbor chunk vectors & similarity scores
  ▼
Context Construction (ContextBuilder)
  │
  ├── Format chunks into structured prompt context blocks with source headers
  ├── Enforce context length limit (RAG_MAX_CONTEXT_CHARS=20000)
  ▼
LLM Generation (BaselineGenerator + LLMProvider)
  │
  ├── Format system prompt (strict non-hallucination ground rules)
  ├── Generate answer using configured provider (Mock, OpenAI, or Gemini)
  ▼
Response & Log Persistence
  ├── Calculate high-precision latencies (retrieval_ms, generation_ms, total_ms)
  ├── Persist QueryLog record in PostgreSQL
  └── Return RAGQueryResponse to Frontend
```

---

## 2. Database Schema (`query_logs`)

- `id` (UUID, Primary Key)
- `workspace_id` (UUID, Foreign Key → `workspaces.id`, Indexed)
- `user_id` (UUID, Foreign Key → `users.id`, Indexed)
- `query` (Text)
- `top_k` (Integer, Default 5)
- `retrieved_chunks` (Integer, Default 0)
- `retrieval_latency_ms` (Float)
- `generation_latency_ms` (Float)
- `total_latency_ms` (Float)
- `llm_provider` (String)
- `llm_model` (String)
- `created_at` (Timestamp, Indexed)

Alembic Migration: `003_query_logs.py`

---

## 3. LLM Provider Abstraction

- Interface: `LLMProvider` (`async generate(prompt, system_prompt) -> LLMResponse`)
- Providers:
  - `MockLLMProvider`: Deterministic local mock provider for offline development and unit tests (requires zero API keys).
  - `OpenAILLMProvider`: OpenAI Chat Completions integration (`gpt-4o-mini`).
  - `GeminiLLMProvider`: Google Gemini REST API integration (`gemini-1.5-flash`).
- Factory: `get_llm_provider()` selects provider based on `LLM_PROVIDER` environment variable.

---

## 4. REST API Endpoint

`POST /api/v1/rag/query`

Request:
```json
{
  "workspace_id": "UUID",
  "query": "What does Phase 5 introduce?",
  "top_k": 5
}
```

Response:
```json
{
  "answer": "Based on the provided documents: Phase 5 introduces baseline dense vector search and LLM answer generation.",
  "sources": [
    {
      "document_id": "UUID",
      "document_name": "rag_overview.txt",
      "chunk_id": "UUID",
      "chunk_index": 0,
      "page_number": 1,
      "score": 0.8842
    }
  ],
  "retrieval": {
    "top_k": 5,
    "returned_chunks": 1,
    "retrieval_latency_ms": 12.4
  },
  "generation": {
    "provider": "mock",
    "model": "mock-baseline-v1",
    "generation_latency_ms": 0.5
  },
  "total_latency_ms": 13.1
}
```

---

## 5. Verification & Testing

- **Backend Pytest Suite**: 40 passing tests (100% pass rate).
- **Frontend Production Build**: Next.js 14 static optimization passed (13/13 pages compiled).
- **Database Migration**: `003_query_logs.py` applied cleanly.
- **Workspace Isolation**: Tested and verified that User B cannot query User A's workspace documents.

---

## 6. Manual Real LLM Verification Guide

To configure and verify RAGForge using a **Real LLM** (such as OpenAI `gpt-4o-mini` or Google Gemini `gemini-1.5-flash`):

### 1. Configuration in `.env`
Set the environment variables in your root `.env` or `backend/.env`:

```bash
# Provider options: "openai", "gemini", or "mock"
LLM_PROVIDER=openai

# OpenAI Configuration
OPENAI_API_KEY=sk-proj-your-api-key-here
OPENAI_MODEL=gpt-4o-mini

# Gemini Configuration (Optional if using provider=gemini)
# GEMINI_API_KEY=your-gemini-api-key
# GEMINI_MODEL=gemini-1.5-flash
```

### 2. Provider Validation Rules
- **Supported Providers**: `mock`, `openai`, `gemini`.
- **Missing API Key / Invalid Provider**: Instantiating an invalid provider or a real provider without an API key raises `HTTPException 503 (Service Unavailable)`.
- **Empty Retrieval Handling**: If no indexed chunks are retrieved (`returned_chunks == 0`), RAGForge returns `"I couldn't find enough relevant information in the workspace documents to answer this question."` immediately without calling the LLM API.

### 3. Quick Terminal Test (Python Script)
Run this command from the project root to test live answer generation against the backend:

```bash
python3 -c '
import asyncio, os
from dotenv import load_dotenv
load_dotenv()
from app.providers.llm.factory import get_llm_provider
from app.core.config import settings

async def main():
    print(f"Active Provider: {settings.LLM_PROVIDER}")
    llm = get_llm_provider(settings.LLM_PROVIDER)
    response = await llm.generate("What is 2+2?")
    print(f"Model: {response.model}")
    print(f"Response: {response.content}")

asyncio.run(main())
'
```

### 4. Searching via Frontend UI
1. Start PostgreSQL and Redis: `docker compose up -d`
2. Start Backend: `cd backend && .venv/bin/uvicorn app.main:app --reload`
3. Start Frontend: `cd frontend && npm run dev`
4. Log into RAGForge at `http://localhost:3000`.
5. Upload a document in your active workspace via Document Management (`/documents`).
6. Navigate to **Search Engine** (`/search`), enter a query, and click **Execute Query**.
7. Confirm that the top provider badge displays **OPENAI: GPT-4O-MINI** (or your active provider) with real generated response content and accurate latency metrics.

