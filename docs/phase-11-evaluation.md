# Phase 11 — Benchmark & Evaluation Lab Specification

## 1. Overview
The **RAGForge Benchmark & Evaluation Lab** enables systematic, reproducible, and quantitative evaluation of multi-stage RAG pipeline configurations (Dense, BM25, Hybrid, Cross-Encoder Reranking, Adaptive RAG, Context Compression, and Answer Verification) across retrieval effectiveness, generation accuracy, and latency profiles.

---

## 2. Evaluation Metrics

### 2.1 Retrieval Metrics
Retrieval evaluation compares candidate chunks against ground-truth items using strict matching rules:
1. **Primary Matching Unit**: `chunk_id`.
2. **Fallback Matching**: `document_id` or `text_match`.
3. **Matching Record**: Each result explicitly records `matching_method` (`chunk_id`, `document_id`, `text_match`).

#### Formulas:
- **Precision@K** ($K \in \{1, 3, 5, 10\}$):
  $$\text{Precision@K} = \frac{|\text{Retrieved Top-K} \cap \text{Ground Truth}|}{K}$$

- **Recall@K** ($K \in \{1, 3, 5, 10\}$):
  $$\text{Recall@K} = \frac{|\text{Retrieved Top-K} \cap \text{Ground Truth}|}{|\text{Ground Truth}|}$$

- **Mean Reciprocal Rank (MRR)**:
  $$\text{MRR} = \frac{1}{N} \sum_{i=1}^N \frac{1}{\text{rank}_i}$$
  where $\text{rank}_i$ is the position of the first relevant item (or $0$ if no relevant item is retrieved).

- **Normalized Discounted Cumulative Gain (NDCG@K)** ($K \in \{5, 10\}$):
  $$\text{DCG@K} = \sum_{i=1}^K \frac{2^{\text{rel}_i} - 1}{\log_2(i + 1)}, \quad \text{NDCG@K} = \frac{\text{DCG@K}}{\text{IDCG@K}}$$
  Supports binary relevance ($\text{rel}_i \in \{0, 1\}$) and graded relevance when provided.

---

### 2.2 Generation & Faithfulness Metrics

- **Faithfulness (Grounding)**: Maps Phase 10 `AnswerVerifier` claim extraction and verification:
  $$\text{Faithfulness} = \frac{\text{supported\_claims} + 0.5 \times \text{partially\_supported\_claims}}{\text{total\_claims}}$$
  *Zero-claims edge case*: Recorded explicitly with `zero_claims_edge_case: True`.

- **Answer Relevance**: Labeled explicitly as `"LLM-based Answer Relevance"`, storing evaluator provider, model identifier, prompt version, and timestamp. Not treated as absolute ground truth.

---

### 2.3 Latency Statistics
Monotonic timers measure stage elapsed times in milliseconds:
- `analysis`
- `retrieval`
- `reranking`
- `compression`
- `generation`
- `verification`
- `total`

For each stage and overall pipeline, aggregate distributions calculate: `count`, `mean`, `median`, `p95`, `min`, `max`, and `stddev`.
*Note*: Aggregate means of individual stages are never summed to estimate total pipeline latency; total latency is measured directly.

---

## 3. Reproducibility & Immutability
Each `EvaluationRun` takes a full snapshot of:
- Dataset ID & Dataset Version
- Question & Ground-truth IDs snapshot
- RAG Pipeline Configuration
- Model Identifiers
- Reproducibility Fingerprint: SHA-256 hash of `(dataset_version, question_ids, config_snapshot, models_snapshot)`.

---

## 4. Research Limitations
1. **Dataset Dependency**: Benchmark metrics reflect performance on specific dataset compositions and domain distributions.
2. **Ground-Truth Quality**: Metrics depend directly on the completeness and accuracy of annotated ground truth.
3. **LLM Non-Determinism**: Generative model outputs may exhibit stochastic variation across execution runs.
4. **Evaluator Variance**: Automated LLM-based answer relevance scoring carries heuristic bias.
5. **Semantic vs Human Relevance**: String and vector matching metrics approximate but do not fully replace human judgment.
6. **Verifier Heuristics**: Natural language claim verification uses automated NLI models with finite precision.
7. **Hardware & Latency Variability**: Execution latencies are subject to hardware specs, network conditions, and API provider rate limits.
8. **No Universal Superiority**: Superior metrics on one dataset do not guarantee general domain dominance.
