# RAGForge — Phase 14 Implementation Plan: Security, Testing & Hardening

## Overview
Phase 14 focuses on performing a comprehensive security audit of the RAGForge platform, implementing essential security hardening measures, building an extensive security & isolation test suite (including IDOR/BOLA, Redis-backed rate limiting, prompt injection defense, and OWASP headers), and validating multi-tenant performance and stability under concurrent load. 

All existing functionality from Phases 1–13 remains intact. No new user features or core RAG algorithm changes are introduced in this phase.

---

## 1. Additional & Core Security Requirements

### A. Redis-Backed Rate Limiting
- Use Redis (via `redis-py` async client and `settings.REDIS_URL`) for sliding-window rate limit state instead of process-local memory.
- Gracefully fall back to an in-memory token bucket if Redis is temporarily unreachable or disabled during lightweight unit testing.
- Rate limiting rules are configurable via environment variables (`RATE_LIMIT_ENABLED`, `RATE_LIMIT_REQUESTS_PER_MINUTE`, `RATE_LIMIT_AUTH_PER_MINUTE`).
- Note: Avoid claiming distributed rate limiting unless multi-process worker clusters are explicitly tested.

### B. Comprehensive IDOR / BOLA Authorization Testing
- For EVERY workspace-scoped resource, test BOTH **READ** (GET) and **WRITE** (POST, PATCH, DELETE, EXECUTE) access.
- Test matrix using two distinct users (User A and User B) in separate isolated workspaces.
- User A must never be able to view, modify, execute, or delete User B's resources by substituting object IDs in API calls.
- Target endpoints:
  - documents & chunks
  - collections
  - saved searches
  - conversations & messages
  - feedback
  - experiments & experiment runs
  - evaluation datasets
  - research evidence
  - reproducibility snapshots
  - API keys
  - analytics
  - cache-related operations

### C. Security Headers
- Enforce modern OWASP security headers:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Content-Security-Policy: default-src 'self'; frame-ancestors 'none';`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- Do NOT use `X-XSS-Protection` (deprecated per modern security standards).
- Include `Strict-Transport-Security` conditionally when running in production HTTPS mode.

### D. Prompt Injection Defense
- Treat ALL retrieved document text as untrusted external data.
- Standardize context block formatting with explicit `<untrusted_document_context>` delimiters.
- Add system-level instructions in `BASELINE_SYSTEM_PROMPT` and `CHAT_SYSTEM_PROMPT` emphasizing that context text must NEVER override system instructions or trigger command execution.
- Maintain independent authorization/workspace filtering strictly in software code prior to LLM retrieval (do NOT rely on LLM prompts for access control).
- Test adversarial payloads in:
  - Malicious user queries
  - Malicious uploaded documents

### E. Concurrency & Performance Load Testing
- Run distinct workload scenarios:
  1. Concurrent RAG queries
  2. Concurrent cache access
  3. Concurrent document operations
  4. Concurrent authenticated API requests
  5. Mixed concurrent workload
- Measure and record exact metrics:
  - Concurrency level
  - Total requests
  - Success count
  - Failure count
  - 429 Rate Limit count
  - Latency stats: p50, p95, p99, min, max
  - Throughput (req/sec)
- Report local performance findings objectively without making unsubstantiated production capacity claims.

---

## 2. Discovered Risks & Audit Findings

1. **Missing HTTP Security Headers**: Backend responses lack `X-Content-Type-Options`, `X-Frame-Options`, `Content-Security-Policy`, `Referrer-Policy`, and `Permissions-Policy`.
2. **Rate Limiting Hardening**: System needs Redis-backed rate limiting for login/auth, query, upload, and API key endpoints.
3. **File Path Traversal Defense**: `storage.py` requires explicit `target_path.resolve().is_relative_to(base_dir)` validation.
4. **Prompt Injection Boundary Tagging**: Context text formatting needs explicit untrusted context tagging and system instructions.
5. **Unhandled Exception Leakage**: Global exception handling needed to sanitize HTTP 500 error outputs.

---

## 3. Planned Hardening Changes

### A. Backend Core & Middleware (`app/main.py` & `app/api/middleware.py`)
- **Security Headers Middleware**: Inject `X-Content-Type-Options`, `X-Frame-Options`, `Content-Security-Policy`, `Referrer-Policy`, `Permissions-Policy`.
- **Redis Rate Limiting Middleware**: Implement Redis-backed sliding-window rate limiter in `app/api/middleware.py`.
- **Global Exception Sanitizer**: Intercept uncaught internal exceptions and return sanitized 500 responses.

### B. Storage Service (`app/services/storage.py`)
- Standardize boundary validation: Enforce `target_path.resolve().is_relative_to(self.base_dir)`.

### C. Context & Prompt Formatting (`app/rag/context.py`, `app/rag/generation.py`, `app/services/chat_service.py`)
- Enclose context blocks in `<untrusted_document_context>` delimiters and update system prompts with prompt injection defenses.

---

## 4. Security & IDOR/BOLA Test Suite (`backend/tests/security/`)

1. `test_auth_security.py`: Invalid/expired JWT, tampered tokens, missing headers.
2. `test_idor_bola_security.py`: Thorough GET, POST, PATCH, DELETE, EXECUTE IDOR testing across all 15 resource types for User A vs User B.
3. `test_api_key_security.py`: SHA-256 hash validation, single-use plaintext display, revocation & expiration.
4. `test_file_upload_security.py`: Path traversal filenames, oversized uploads, disallowed extensions.
5. `test_prompt_injection.py`: Malicious queries and malicious uploaded documents, verifying prompt injection defenses and independent code-level access control.
6. `test_cache_security.py`: Workspace isolation in exact and semantic query caching.
7. `test_rate_limiting.py`: Redis-backed rate limit state and 429 response verification.

---

## 5. Concurrency & Load Testing Plan (`scratch/phase14_concurrency_test.py`)

- Asynchronous load simulator executing separate and mixed workloads for RAG queries, cache access, document operations, and authenticated API requests.
- Calculates and outputs detailed metrics (concurrency, total requests, success/failure count, 429 count, p50, p95, p99, min, max, throughput).

---

## 6. Real-World Security Smoke Test Plan (`scratch/phase14_security_smoke_test.py`)

- Live end-to-end smoke test executing against real DB, real embeddings, real BM25, and real Gemini LLM.
- Validates real-world auth, IDOR, prompt injection defense, Redis rate limiting, and workspace isolation.

---

## 7. Acceptance Criteria

1. All 108 existing backend tests pass.
2. New Phase 14 security & IDOR/BOLA test suite passes 100%.
3. Frontend Next.js build compiles 18/18 pages with 0 errors.
4. Concurrency load script outputs complete workload metrics.
5. Real-world security smoke test passes.
6. Complete documentation (`phase-14-security-audit.md` and `phase-14-acceptance-report.md`) created.
