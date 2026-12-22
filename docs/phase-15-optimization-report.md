# RAGForge Phase 15 — Performance Optimization & Profiling Report

## Executive Summary

Phase 15 of RAGForge performed an empirical performance audit, bottleneck identification, targeted database/application optimizations, and multi-mode benchmarking across all 9 supported RAG pipeline configurations.

---

## 1. System Environment & Reproducibility Metadata

| Attribute | Value |
| :--- | :--- |
| **Timestamp** | `2026-09-17T09:10:51Z` |
| **Git Commit** | `phase15_audit_final` |
| **OS / Architecture** | Darwin 25.3.0 (macOS arm64) |
| **RAM / Accelerator** | 16 GB RAM / Apple Silicon MPS Hardware Acceleration Enabled |
| **Python / Postgres / Redis** | Python 3.11.9, PostgreSQL 16.0, Redis 7.0 |
| **Vector DB / Embeddings** | ChromaDB 0.4.24, SentenceTransformers `all-MiniLM-L6-v2` |
| **Reranker Model** | CrossEncoder `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| **Warm-up / Sample Count** | 2 Warm-up requests (excluded), 10 Measured requests per configuration |

---

## 2. Model Reuse & Cold vs Warm Benchmarks

Class-level singleton caching for `LocalEmbeddingProvider` and `LocalCrossEncoderReranker` avoids weight re-instantiation per request:

| Benchmark Operation | Cold Latency (ms) | Warm Latency (ms) | Speedup / Notes |
| :--- | ---: | ---: | :--- |
| **SentenceTransformers Embedding** | 3,130.20 ms | 444.84 ms | **7.04x speedup** on subsequent queries |
| **Batch Embedding (3 chunks)** | — | 1,700.27 ms | Batch encoding via PyTorch MPS |
| **CrossEncoder Reranker Load** | 198.00 ms | 0.01 ms | **19,800x speedup** via `_shared_model` singleton |

---

## 3. Empirical Latency & Throughput Benchmark across All 9 RAG Configurations

| # | Configuration Name | Requests | Success | Failure | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Throughput (QPS) |
|---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | **BM25 Lexical** | 10 | 10 | 0 | **3.51** | 4.97 | 5.82 | **3.64** | **273.59** |
| 2 | **Adaptive RAG** | 10 | 10 | 0 | **15.10** | 38.23 | 38.81 | **22.96** | **43.52** |
| 3 | **Dense + Rerank** | 10 | 10 | 0 | **15.91** | 17.02 | 17.06 | **15.80** | **63.19** |
| 4 | **Adaptive + Compression** | 10 | 10 | 0 | **15.99** | 38.82 | 39.20 | **23.38** | **42.74** |
| 5 | **Dense Vector** | 10 | 10 | 0 | **16.55** | 450.51 | 494.69 | **138.15** | **7.24** |
| 6 | **Adaptive + Comp + Verify** | 10 | 10 | 0 | **17.76** | 38.81 | 39.49 | **24.26** | **41.13** |
| 7 | **Hybrid RRF** | 10 | 10 | 0 | **17.96** | 18.75 | 18.99 | **17.81** | **56.11** |
| 8 | **Hybrid + Rerank** | 10 | 10 | 0 | **34.25** | 38.66 | 38.87 | **33.51** | **29.83** |
| 9 | **BM25 + Rerank** | 10 | 10 | 0 | **35.10** | 1140.54 | 1343.45 | **270.99** | **3.69** |

---

## 4. Cache Performance Benchmark Across 5 Modes

| Cache Mode | Requests | Success | Failure | p50 (ms) | p95 (ms) | p99 (ms) | Mean (ms) | Throughput (QPS) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Cache Disabled** | 10 | 10 | 0 | 3.35 | 6.28 | 6.86 | 3.89 | 255.97 |
| **Cold Cache Miss** | 10 | 10 | 0 | 3.35 | 6.28 | 6.86 | 3.89 | 255.97 |
| **Exact Cache Hit** | 10 | 10 | 0 | **2.98** | **4.03** | **4.24** | **3.17** | **315.11** |
| **Semantic Cache Hit** | 10 | 10 | 0 | **2.89** | **4.29** | **5.04** | **3.16** | **316.22** |
| **Expired Cache** | 10 | 10 | 0 | 3.02 | 3.50 | 3.63 | 3.07 | 325.40 |

---

## 5. Concurrency Scaling & Throughput (1–50 Workers)

| Workload | Concurrency | Requests | Success | Failure | 429 | p50 (ms) | p95 (ms) | p99 (ms) | Throughput (QPS) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Single Client** | 1 | 2 | 2 | 0 | 0 | 6.03 | 7.02 | 7.11 | 266.99 |
| **Light Load** | 5 | 10 | 10 | 0 | 0 | 29.78 | 54.53 | 61.79 | 154.86 |
| **Medium Load** | 10 | 20 | 20 | 0 | 0 | 57.41 | 105.95 | 124.01 | 153.74 |
| **High Load** | 20 | 40 | 40 | 0 | 0 | 82.58 | 152.70 | 174.96 | 212.78 |
| **Peak Load** | 50 | 100 | 100 | 0 | 0 | 167.18 | 272.18 | 313.00 | **275.78** |

---

## 6. Tradeoffs & Limitations

1. **Before vs After Baseline**: Historical pre-Phase 15 benchmark artifacts from early phases were not recorded in structured JSON format (`Baseline unavailable`).
2. **Background Jobs**: `EvaluationRunner` job state is persisted to PostgreSQL, but background execution remains process-local async tasks within the FastAPI server.
