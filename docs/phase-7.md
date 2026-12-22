# Phase 7 — Hybrid Retrieval & Reciprocal Rank Fusion (RRF)

## Overview

Phase 7 enhances RAGForge's retrieval subsystem from baseline dense semantic search to a multi-strategy engine supporting:
1. **Dense Retrieval** (`dense`): Vector search via SentenceTransformers (`all-MiniLM-L6-v2`) and ChromaDB.
2. **BM25 Lexical Retrieval** (`bm25`): Keyword search using `rank_bm25` (`BM25Okapi`).
3. **Hybrid Retrieval** (`hybrid`): Fusion of Dense + BM25 using Reciprocal Rank Fusion ($RRF = \sum \frac{1}{60 + rank}$).

---

## Technical Changes

### Database & Models
- Migration: `backend/alembic/versions/005_hybrid_retrieval.py`
- `QueryLog` table updated with `retrieval_strategy` tracking column (`String(50)`, default `'dense'`).

### Retrieval Subsystem Architecture (`backend/app/rag/retrieval/`)
- `types.py`: `RetrievalStrategy` Enum and `RetrievedChunk` model with `dense_rank`, `bm25_rank`, `rrf_score`.
- `fusion.py`: `ReciprocalRankFusion` implementation with $k=60$.
- `bm25.py`: `BM25Retriever` implementing deterministic tokenization and `BM25Okapi` scoring over workspace chunks.
- `dense.py`: `DenseRetriever` returning standardized `RetrievedChunk` models.
- `hybrid.py`: `HybridRetriever` running dense and BM25 retrievers and fusing via RRF.
- `factory.py`: `get_retriever(strategy)` factory function.

### Service & API Endpoints
- `RAGService.execute_query`: Accepts `retrieval_strategy` parameter (`dense`, `bm25`, `hybrid`). Logs strategy in `QueryLog`.
- `ChatService.execute_chat`: Accepts `retrieval_strategy` parameter (`dense`, `bm25`, `hybrid`). Attaches strategy badge to assistant responses.

### Frontend Interface
- `services/rag.ts` & `services/chat.ts`: Updated API request models with `retrieval_strategy`.
- `app/search/page.tsx`: Strategy Selector UI dropdown and retrieval latency/strategy metrics display.
- `app/chat/page.tsx` & `ChatComposer.tsx`: Strategy selector toolbar allowing per-message strategy switching, and strategy badge rendered in message bubbles.

---

## Verification Results

- **Backend Pytest Suite**: 55 / 55 tests passed (100% pass rate).
- **Next.js Production Build**: `npm run build` completed cleanly with zero warnings/errors.
