# Phase 8 — Second-Stage Reranking with Local Cross-Encoder

## Overview

Phase 8 introduces a **modular second-stage reranking layer** to RAGForge using a local Cross-Encoder model (`cross-encoder/ms-marco-MiniLM-L-6-v2`). Reranking operates **after** first-stage retrieval (Dense, BM25, or Hybrid RRF) and **before** Context Building and LLM Generation.

---

## Architecture & Pipeline Flow

```text
User Query
    ↓
Retrieval Strategy (Dense / BM25 / Hybrid)
    ↓
Candidate Chunks (RERANKER_CANDIDATES = 20)
    ↓
Cross-Encoder Reranker (ms-marco-MiniLM-L-6-v2)
    ↓
Reranked Chunks (RERANKER_TOP_K = 5)
    ↓
Context Builder
    ↓
LLM Generation (Gemini / OpenAI / Mock)
    ↓
Answer + Citations + Latency Metrics
```

---

## Technical Details

### 1. Configuration (`backend/app/core/config.py`)
- `RERANKING_ENABLED`: Default `False` (backwards-compatible with Phase 7).
- `RERANKER_PROVIDER`: `"local"` (`cross_encoder`) or `"noop"`.
- `RERANKER_MODEL`: `"cross-encoder/ms-marco-MiniLM-L-6-v2"`.
- `RERANKER_CANDIDATES`: `20` (Candidate pool size).
- `RERANKER_TOP_K`: `5` (Final top-k chunks passed to LLM context).
- `RERANKER_DEVICE`: `"auto"` (Detects Apple Silicon MPS, CUDA, or CPU fallback).

### 2. Database Migration (`backend/alembic/versions/006_reranking.py`)
Adds 4 new tracking columns to `query_logs`:
- `reranking_enabled` (`Boolean`, default `false`)
- `reranker_provider` (`String(50)`, nullable `true`)
- `reranker_model` (`String(100)`, nullable `true`)
- `reranking_latency_ms` (`Float`, default `0.0`)

### 3. Chunk & Citation Metadata (`backend/app/rag/retrieval/types.py`)
- Added `rerank_score` (`Optional[float]`) and `rerank_rank` (`Optional[int]`) to `RetrievedChunk`.
- Added property `@property def text(self) -> str: return self.content` to ensure input pairs `(query, chunk.text)` format cleanly.
- Preserved all Phase 7 metadata (`dense_rank`, `bm25_rank`, `rrf_score`, `score`, `retrieval_strategy`).

### 4. Reranking Module (`backend/app/rag/reranking/`)
- `base.py`: `BaseReranker` abstract base class.
- `cross_encoder.py`: `LocalCrossEncoderReranker` implementing lazy loading, device resolution (`MPS`/`CUDA`/`CPU`), batch prediction, descending score sorting, and rank assignment.
- `noop.py`: `NoOpReranker` bypass implementation.
- `factory.py`: `get_reranker(provider)` factory.

### 5. API Schemas & Metrics
- Search API (`/api/v1/rag/query`) & Chat API (`/api/v1/chat`) support `reranking_enabled: Optional[bool]`.
- Latency breakdown is reported separately:
  - `retrieval_latency_ms`
  - `reranking_latency_ms`
  - `generation_latency_ms`
  - `total_latency_ms`

---

## Verification Results

- **Backend Pytest Suite**: 62 / 62 tests passed (100% pass rate across unit, integration, and real CrossEncoder model tests).
- **Frontend Production Build**: `npm run build` compiled cleanly with 0 build or TypeScript errors.
