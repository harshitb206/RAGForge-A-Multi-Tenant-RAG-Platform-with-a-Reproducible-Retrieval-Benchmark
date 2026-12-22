# RAGForge — Phase 15 Implementation Plan: Optimization & Production Deployment

## Overview
Phase 15 systematically optimizes the RAGForge platform across database indexing, connection pooling, RAG pipeline profiling, embedding and retrieval efficiency, reranker model reuse, Redis caching, background job durability, API pagination, frontend data loading, observability, health checks, and production Docker deployment configuration.

All Phase 1–14 functionality and security contracts remain strictly preserved.

---

## 1. Planned Technical Optimizations & Architectural Changes

### A. Database Optimization & Connection Pooling
- **Alembic Migration (`012_phase15_optimization.py`)**: Add composite/b-tree indexes on high-frequency query filters:
  - `documents(workspace_id, created_at)`
  - `document_chunks(workspace_id, document_id)`
  - `conversations(workspace_id, updated_at)`
  - `messages(conversation_id, created_at)`
  - `query_logs(workspace_id, created_at)`
  - `evaluation_runs(workspace_id, dataset_id)`
  - `cache_entries(workspace_id, config_fingerprint, expires_at)`
  - `api_keys(workspace_id, key_hash)`
  - `collections(workspace_id)`
  - `saved_searches(workspace_id)`
- **SQLAlchemy Eager Loading & Query Tuning**: Replace N+1 queries with `selectinload`/`joinedload` in document and conversation repositories.
- **Configurable Connection Pool (`app/db/session.py`)**: Expose `DB_POOL_SIZE` (default: 20), `DB_MAX_OVERFLOW` (default: 10), `DB_POOL_TIMEOUT` (default: 30), `DB_POOL_RECYCLE` (default: 1800), and `DB_POOL_PRE_PING` (default: True) via `settings`.

### B. RAG Pipeline Stage-Level Profiling & Performance Tracing
- **Pipeline Latency Instrumentation**: Instrument RAG query flow (`app/rag/service.py` & `app/schemas/rag.py`) to report detailed execution timing:
  ```json
  "performance_trace": {
    "query_processing_ms": 1.2,
    "embedding_ms": 15.4,
    "dense_retrieval_ms": 8.1,
    "bm25_ms": 4.3,
    "hybrid_fusion_ms": 0.8,
    "reranking_ms": 12.0,
    "compression_ms": 5.1,
    "generation_ms": 120.5,
    "verification_ms": 18.2,
    "cache_lookup_ms": 1.1,
    "total_ms": 186.7
  }
  ```

### C. Embedding & Model Reuse Optimization
- Maintain singleton model instances for SentenceTransformers (`LocalEmbeddingProvider`) and CrossEncoder (`LocalCrossEncoderReranker`) to eliminate redundant weight reload overhead per query.
- Optimize batch embedding operations during document ingestion.

### D. BM25 & Retrieval Optimization
- Cache BM25 workspace index instances in memory, with invalidation triggers when documents are uploaded, reprocessed, or deleted in a workspace.
- Preserve strict workspace isolation and `RRF k=60` fusion semantics.

### E. Redis & Semantic Cache Optimization
- Optimize Redis connection pool reuse in `app/api/middleware.py` and `app/services/cache_service.py`.
- Ensure exact and semantic cache lookups strictly enforce `workspace_id`, `collection_id`, and `config_fingerprint` boundaries.

### F. Background Job Architecture Audit
- Audit `EvaluationRunner` process-local task queue.
- Implement database-backed state tracking (`status`, `processed_questions`, `total_questions`, `error_message`, `completed_at`) so background evaluation jobs persist status across application restarts and can be reliably polled.

### G. API Pagination & Frontend Performance
- Add optional `page` and `page_size` pagination support to `/api/v1/documents`, `/api/v1/conversations`, `/api/v1/query-logs`, and `/api/v1/evaluation/runs`.
- Deduplicate redundant API calls in Next.js frontend pages.

### H. Health Checks & Observability
- Update `/health` (liveness check returning basic component availability).
- Implement `/health/ready` (readiness check actively testing PostgreSQL DB ping and Redis ping).
- Add stage-level timing and request tracing tags in Structlog while keeping credentials, API keys, and sensitive data redacted.

### I. Production Docker & Deployment Configuration
- Create `backend/Dockerfile` (Multi-stage build, non-root user `appuser`, health check, Uvicorn server).
- Create `frontend/Dockerfile` (Multi-stage build for Next.js standalone output).
- Create `docker-compose.yml` and `docker-compose.prod.yml` orchestrating PostgreSQL 16, Redis 7, Backend, and Frontend containers with health dependency checks.
- Update `.env.example` with production configuration guidelines (`DEBUG=False`, strong secrets, pool sizes).

---

## 2. Verification & Testing Strategy

1. **Automated Pytest Suite**:
   - Verify all 129 existing Phase 1–14 tests pass cleanly.
   - Add new Phase 15 unit/integration tests for database indexes, connection pool config, stage-level RAG timing traces, readiness health check (`/health/ready`), and BM25 index invalidation.
2. **Frontend Production Build**:
   - Run `cd frontend && npm run build` to verify 0 build errors.
3. **Comprehensive Performance Benchmark Script (`scratch/phase15_performance_benchmark.py`)**:
   - Measures latency (p50, p95, p99, min, max, mean) and throughput across:
     - 9 RAG configurations (Dense, Dense+Rerank, BM25, BM25+Rerank, Hybrid, Hybrid+Rerank, Adaptive, Adaptive+Compression, Adaptive+Compression+Verification).
     - Cold query vs exact cache hit vs semantic cache hit vs cache disabled.
     - Multi-concurrency load levels (1, 5, 10, 20 workers).
4. **Real-World Optimization & Deployment Smoke Test (`scratch/phase15_deployment_smoke_test.py`)**:
   - Live end-to-end verification covering DB, Redis, ChromaDB, SentenceTransformers, BM25, CrossEncoder, Gemini/Mock LLM, security headers, rate limiting, RAG pipeline tracing, and readiness health checks.
5. **Phase 15 Documentation**:
   - `docs/phase-15-implementation-plan.md`
   - `docs/phase-15-optimization-report.md`
   - `docs/phase-15-deployment-guide.md`
   - `docs/phase-15-acceptance-report.md`
   - `walkthrough.md` artifact
