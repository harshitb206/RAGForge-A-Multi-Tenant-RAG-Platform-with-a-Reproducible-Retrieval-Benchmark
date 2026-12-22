# Phase 13: Premium Platform & Research Operations

## Overview
Phase 13 elevates RAGForge from an advanced RAG search engine into an enterprise-ready, production-grade RAG platform, research experimentation hub, reproducibility platform, and analytics suite.

All Phase 1–12 RAG capabilities remain strictly preserved, with full workspace isolation, multi-tenant security, SHA-256 API key authentication, semantic/exact caching, document collections, answer feedback loops, experiment tracking over Phase 11 evaluation datasets, research evidence logging with JSON/CSV export, and workspace analytics telemetry.

---

## Technical Specifications

### 1. API Key Management
- **Key Schema**: Prefix `rf_live_` followed by cryptographically secure random bytes.
- **Security**: Plaintext key is displayed **ONLY once** upon creation. Database stores SHA-256 hash (`key_hash`).
- **Auth Middleware**: Supports standard `Authorization: Bearer rf_live_...` headers seamlessly alongside JWT HttpOnly cookies.

### 2. Document Collections
- **Organization**: Logical grouping of documents within workspaces (`collections` table).
- **RAG Filter**: `collection_id` passed in `RAGQueryRequest` restricts retrieval candidates strictly to documents in that collection.

### 3. Semantic & Exact Cache
- **SHA-256 Config Fingerprint**: SHA-256 hash computed over workspace ID, collection ID, retrieval strategy, top_k, reranking settings, compression, verification, and advanced RAG configuration.
- **Exact Hit**: O(1) query lookup on `config_fingerprint` + exact `query_text`. Sub-20ms response time.
- **Semantic Hit**: Cosine similarity >= 0.92 on query embedding over matching `config_fingerprint`. Sub-100ms response time.

### 4. Saved Searches & Search History
- **Saved Search**: Save query string + strategy + reranking/compression/verification configs + collection filter.
- **History**: Telemetry stored in `query_logs` for auditability and analytical metrics.

### 5. Answer Feedback & Alignment
- **Feedback**: Rating (`positive` / `negative`), reason taxonomy (`accurate_citations`, `incorrect_facts`, `hallucination`, `too_verbose`, etc.), optional commentary.

### 6. Research Experimentation & Evidence Log
- **Experiments**: Structured research studies linked to Phase 11 `EvaluationDataset`. Executes via `EvaluationRunner` to compute metrics (MRR, P@1, P@5, R@5, NDCG@5, Faithfulness).
- **Evidence Log**: Immutable research observations with exportable JSON & CSV reports.

### 7. Analytics Dashboard
- **Telemetry**: Workspace query count, document count, active API keys, cache hit rate.
- **Retrieval Breakdown**: Distribution across Dense, BM25, Hybrid, Reranked queries.
- **Latency Breakdown**: Stage timers (Analysis, Transformation, Retrieval, Reranking, Compression, Generation, Verification).
- **Feedback Metrics**: Positive/negative feedback counts and satisfaction percentage.

---

## DB Schema (`011_premium_platform.py`)
- `api_keys`
- `collections`
- `saved_searches`
- `feedback`
- `experiments` & `experiment_runs`
- `research_evidence`
- `cache_entries`
- Updated `documents` (`collection_id`) and `query_logs` (`experiment_id`, `cache_hit`, `cache_type`)

---

## Automated Verification
- **Backend Tests**: 108/108 tests passing (100% pass rate).
- **Frontend Build**: 18 static pages compiled with 0 errors via `npm run build`.
- **Smoke Test**: `scratch/phase13_realworld_smoke_test.py` executed successfully against PostgreSQL 16 DB and SentenceTransformers / ChromaDB models.
