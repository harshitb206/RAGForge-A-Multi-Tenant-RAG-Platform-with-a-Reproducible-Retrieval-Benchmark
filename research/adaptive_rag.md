# RAGForge Research Notes: Adaptive RAG Routing Layer

## Abstract & Research Context

Adaptive RAG provides a mechanism to dynamically select retrieval strategies (e.g., Dense vector search, BM25 lexical search, or Hybrid RRF fusion with Cross-Encoder reranking) based on query features rather than enforcing a static pipeline for all queries.

> **Explicit Scientific Statement**:
> Adaptive routing is an architectural mechanism; whether it improves retrieval quality or efficiency must be established empirically through benchmarking.

---

## 1. Mathematical & Algorithmic Formulation

The Adaptive Query Analyzer extracts features from query string $q$ deterministically:

$$\text{Score}_{\text{kw}}(q) = f_{\text{tech}}(q) + f_{\text{quoted}}(q) + f_{\text{digits}}(q)$$

$$\text{Score}_{\text{sem}}(q) = f_{\text{question}}(q) + f_{\text{comparison}}(q) + f_{\text{length}}(q)$$

$$\text{Score}_{\text{amb}}(q) = f_{\text{pronoun}}(q) + f_{\text{short}}(q)$$

The confidence metric $\mathcal{C}(q) \in [0, 1]$ represents the feature score magnitude of the classified query intent:

$$\mathcal{C}(q) = \max \left( \text{Score}_{\text{kw}}, \text{Score}_{\text{sem}}, \text{Score}_{\text{amb}} \right)$$

*Note: $\mathcal{C}(q)$ is a rule-based feature confidence score, not a statistically calibrated probability.*

If $\mathcal{C}(q) < \tau_{\text{threshold}}$ (where $\tau = 0.60$), the adaptive policy triggers a fallback to `ADAPTIVE_DEFAULT_STRATEGY` (`dense`).

---

## 2. Adaptive Policy & Candidate Pool Matrix

| Query Category | Detected Features | Selected Strategy | Candidate Pool ($k_{\text{candidate}}$) | Final Top-K ($k_{\text{final}}$) | Reranking | Routing Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **KEYWORD** | Acronyms, code terms, quoted strings | `bm25` | 10 | 5 | Disabled | Exact token matching |
| **SEMANTIC** | Question starters, natural language | `dense` | 10 | 5 | Disabled | Vector semantic similarity |
| **HYBRID** | Tech terms + comparative phrasing | `hybrid` | 10 | 5 | Enabled | RRF fusion + Cross-Encoder reranking |
| **AMBIGUOUS** | Ambiguous pronouns (`it`, `this`), short token length | `hybrid` | 20 | 5 | Enabled | Candidate pool expansion + Cross-Encoder reranking |

---

## 3. Candidate Pool vs. Final Selection Differentiation

In RAGForge, candidate retrieval and final chunk selection are strictly decoupled:
- **Candidate Pool ($k_{\text{candidate}}$)**: The broad set of chunks retrieved during Stage 1 (e.g., $20$ chunks for ambiguous queries).
- **Final Top-K ($k_{\text{final}}$)**: The top $5$ chunks retained after Cross-Encoder reranking or score truncation to be formatted into context for LLM generation.

The Cross-Encoder reranker scores the full candidate pool before any truncation occurs.

---

## 4. Latency & Empirical Benchmarking Methodology

- **Latency Measurement**: Query analysis latency is measured at runtime for each request using high-precision performance counters and recorded in database logs as `query_analysis_latency_ms`. No hard latency threshold is assumed.
- **External Dependencies**: Zero external API calls, LLM invocations, or vector database queries during query analysis.
- **Limitations & Future Work**: Comparative evaluations of retrieval quality (Precision, Recall, MRR, NDCG) across Adaptive RAG vs Static Dense/Hybrid RAG will be conducted in Phase 11.
