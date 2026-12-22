# Phase 9 — Adaptive RAG Routing Layer

## Overview

Phase 9 introduces an **Adaptive RAG Routing Layer** to RAGForge. Instead of relying solely on hardcoded static retrieval strategies, the Adaptive Router deterministically analyzes incoming queries locally (with zero external LLM or API costs) and dynamically selects a retrieval strategy, candidate pool size, and reranking configuration based on query features. Query analysis latency is measured at runtime and recorded in metrics.

> **Scientific Note**: Adaptive routing is an architectural mechanism that dynamically configures retrieval based on query features. Retrieval quality and efficiency gains are subject to empirical benchmarking in Phase 11.

---

## Architecture & Pipeline Flow

```text
User Query
    ↓
Query Analyzer (Local deterministic rule-based feature extraction)
    ↓ (Classifies: KEYWORD / SEMANTIC / HYBRID / AMBIGUOUS + confidence + signals)
Adaptive Router & Policy
    ↓ (Generates RetrievalPlan: strategy, candidate_top_k, final_top_k, reranking_enabled, reason)
Retrieval Strategy (BM25 / Dense / Hybrid)
    ↓ (Candidate Retrieval: candidate_top_k)
Candidate Chunks
    ↓
Phase 8 Cross-Encoder Reranker (Optional/Policy-driven)
    ↓ (Reranked Top-K: final_top_k)
Context Builder
    ↓
LLM Generation (Gemini / OpenAI / Mock)
    ↓
Answer + Citations + Adaptive Decision Metadata + Latency Metrics Breakdown
```

---

## Technical Details

### 1. Query Analyzer (`backend/app/rag/adaptive/analyzer.py`)
- **Deterministic & Local**: Uses feature extraction (acronyms, PascalCase/camelCase, snake_case, quoted strings, question words, comparison indicators, ambiguous pronouns, token count). Independent of external APIs, LLM calls, vector DB access, or document context.
- **Query Analysis Latency**: Designed to be lightweight and local. Latency is measured at runtime and reported as `query_analysis_latency_ms`. No hard latency threshold is imposed.
- **Classification Types**:
  - `KEYWORD`: Technical terms, code identifiers, exact parameters (e.g., `"BM25Okapi parameters"` -> `BM25`).
  - `SEMANTIC`: Conceptual questions, natural phrasing (e.g., `"How does semantic search work?"` -> `Dense`).
  - `HYBRID`: Technical terms + conceptual/comparative phrasing (e.g., `"BM25 vs semantic embeddings"` -> `Hybrid RRF`).
  - `AMBIGUOUS`: Short or ambiguous queries (e.g., `"How does it work?"` -> `Hybrid RRF` with expanded `candidate_top_k=20` + Cross-Encoder reranking).

### 2. Adaptive Policy & Fallback (`backend/app/rag/adaptive/policy.py`)
- Maps query analysis to a `RetrievalPlan`.
- **Low-Confidence Fallback**: If confidence < `ADAPTIVE_CONFIDENCE_THRESHOLD` (0.60), falls back to default strategy (`dense`). The reason explicitly notes the fallback.

### 3. Override Precedence Rules
1. `adaptive_enabled=true` or `retrieval_strategy="adaptive"` -> Adaptive Router executes.
2. `adaptive_enabled=false` -> Explicit `retrieval_strategy` (`dense`/`bm25`/`hybrid`) and explicit `reranking_enabled` are strictly honored.
3. `adaptive_enabled=None`:
   - If explicit `retrieval_strategy` is provided -> Explicit strategy is used.
   - Else -> System uses `ADAPTIVE_RAG_ENABLED` setting.

### 4. Configuration (`backend/app/core/config.py`)
- `ADAPTIVE_RAG_ENABLED`: Default `False` (Opt-in backwards compatibility).
- `ADAPTIVE_DEFAULT_STRATEGY`: `"dense"`.
- `ADAPTIVE_KEYWORD_STRATEGY`: `"bm25"`.
- `ADAPTIVE_SEMANTIC_STRATEGY`: `"dense"`.
- `ADAPTIVE_HYBRID_STRATEGY`: `"hybrid"`.
- `ADAPTIVE_AMBIGUOUS_STRATEGY`: `"hybrid"`.
- `ADAPTIVE_KEYWORD_TOP_K`: `10`.
- `ADAPTIVE_SEMANTIC_TOP_K`: `10`.
- `ADAPTIVE_HYBRID_TOP_K`: `10`.
- `ADAPTIVE_AMBIGUOUS_TOP_K`: `20`.
- `ADAPTIVE_CONFIDENCE_THRESHOLD`: `0.60`.

### 5. Database Schema & Migration (`backend/alembic/versions/007_adaptive_rag.py`)
Adds 6 tracking columns to `query_logs`:
- `adaptive_enabled`: `Boolean`
- `adaptive_query_type`: `String(50)`
- `adaptive_confidence`: `Float`
- `adaptive_strategy`: `String(50)`
- `adaptive_reason`: `Text`
- `query_analysis_latency_ms`: `Float`

### 6. API & Frontend Integration
- Strategy selector in Search & Chat UI includes `Adaptive (Auto-Route)`.
- Adaptive Decision Banner displays query classification, confidence %, selected strategy, pool expansion rules, and detected signals.
- Latency Breakdown Bar displays measured runtime `Analysis Latency`.

---

## Limitations & Future Work

- **Empirical Benchmarking**: Retrieval quality differences across adaptive vs static strategies will be evaluated empirically in Phase 11.
- **Rule-Based Features**: Feature extraction rules are heuristic and deterministic; statistically calibrated intent classifiers can be benchmarked as future enhancements.

---

## Verification Results

- **Backend Pytest Suite**: All tests passed (100% pass rate).
- **Frontend Production Build**: `npm run build` compiled cleanly with 0 build or TypeScript errors.
