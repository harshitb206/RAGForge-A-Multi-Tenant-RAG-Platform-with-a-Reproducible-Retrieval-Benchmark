# Phase 10 — Context Compression & Answer Verification

## 1. Executive Summary

Phase 10 introduces two critical quality and efficiency subsystems to RAGForge:
1. **Local Deterministic Context Compression**: Filters retrieved/reranked candidate chunks down to query-relevant sentences while preserving 100% of citation metadata (`document_id`, `document_name`, `chunk_id`, `page_number`, `chunk_index`, `score`, `retrieval_strategy`, `rerank_score`, `rerank_rank`).
2. **Local Deterministic Answer Verification**: Extracts claims from LLM-generated answers and evaluates their grounding against supplied document context, producing granular metrics (`VERIFIED`, `PARTIALLY_VERIFIED`, `UNSUPPORTED`), grounding scores, and optional single-retry prompt refinement.

---

## 2. Context Compression Subsystem

Located in `backend/app/rag/compression/`:

- `SentenceExtractor`: Performs sentence segmentation and term-overlap / TF-IDF relevance scoring against the user query.
- `LocalContextCompressor`: Selects top $N$ query-relevant sentences per chunk, formats compressed context blocks, calculates compression ratio ($\frac{\text{compressed\_chars}}{\text{original\_chars}}$), and preserves citation metadata.
- `factory.py`: Instantiates `LocalContextCompressor` via `get_compressor()`.

### Performance & Metrics
- Zero external LLM or API dependencies (runs locally in sub-millisecond time).
- Dynamic context length reduction (typically 40%–80% context size reduction).

---

## 3. Answer Verification Subsystem

Located in `backend/app/rag/verification/`:

- `LocalAnswerVerifier`: Splits LLM answer content into claims, checks exact phrase matches and token/entity overlap against context, and computes grounding score.
- **Verification Statuses**:
  - `VERIFIED`: Grounding confidence $\ge \text{threshold}$ and zero unsupported claims.
  - `PARTIALLY_VERIFIED`: Partial term/entity overlap with context.
  - `UNSUPPORTED`: Low token overlap or unsupported claims detected.
- **Single Retry Logic**: When `ANSWER_VERIFICATION_RETRY_ENABLED=true` and an answer is `UNSUPPORTED`, the pipeline triggers a single prompt retry appending strict grounding instructions.

---

## 4. Database Schema Migration

Alembic migration `008_compression_verification.py` adds 16 Phase 10 fields to `query_logs`:
- `compression_enabled` (`BOOLEAN`)
- `original_context_chars` (`INTEGER`)
- `compressed_context_chars` (`INTEGER`)
- `compression_ratio` (`FLOAT`)
- `compression_latency_ms` (`FLOAT`)
- `original_chunk_count` (`INTEGER`)
- `retained_chunk_count` (`INTEGER`)
- `verification_enabled` (`BOOLEAN`)
- `verification_verified` (`BOOLEAN`)
- `verification_confidence` (`FLOAT`)
- `supported_claim_count` (`INTEGER`)
- `partially_supported_claim_count` (`INTEGER`)
- `unsupported_claim_count` (`INTEGER`)
- `verification_latency_ms` (`FLOAT`)
- `verification_retry_attempted` (`BOOLEAN`)
- `verification_retry_succeeded` (`BOOLEAN`)

---

## 5. UI Integration

- **Search Page (`/search`)**: Includes toggle controls for Context Compression and Answer Verification, an Answer Verification Banner showing verdict, grounding score %, and claim details, and a Context Compression Metrics Card showing reduction %.
- **Chat Page (`/chat`)**: Composer controls for Compress/Verify toggles and MessageBubble badges for `COMPRESSED` and `VERIFIED` metadata.
