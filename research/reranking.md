# RAGForge Research Notes: Two-Stage Reranking with Cross-Encoders

## Abstract & Research Context

In Information Retrieval (IR) and RAG architectures, first-stage retrieval (e.g., bi-encoder dense embeddings or BM25 lexical matching) prioritizes speed and scalability over fine-grained token-level cross-attention. First-stage retrievers compute query and document representations independently:

$$\text{Score}_{\text{dense}}(q, d) = \langle \text{Encoder}_q(q), \text{Encoder}_d(d) \rangle$$

While fast for vector indexing, bi-encoders miss subtle token interactions, conditional negations, and exact semantic alignment between query terms and document passages.

---

## 1. Two-Stage Reranking Paradigm

Second-stage reranking introduces a **Cross-Encoder architecture**:

$$\text{Score}_{\text{rerank}}(q, d) = \text{CrossEncoder}(q \oplus d)$$

Where $q \oplus d$ represents the concatenated sequence `[CLS] query [SEP] passage [SEP]` passed into a multi-layer Transformer.

```text
First Stage (Broad Candidate Retrieval):
  Query + Knowledge Base → Top 20 Candidates (Dense / BM25 / Hybrid RRF)

Second Stage (Deep Cross-Attention Reranking):
  Top 20 Candidates + Query → Cross-Encoder → Top 5 Final Reranked Chunks
```

---

## 2. Experimental Strategy Matrix

With Phase 8 implemented, RAGForge supports 6 research retrieval configurations:

1. **Dense Retrieval** (`dense`)
2. **BM25 Lexical Retrieval** (`bm25`)
3. **Hybrid Retrieval + RRF** (`hybrid`)
4. **Dense + Cross-Encoder Reranking** (`dense` + rerank)
5. **BM25 + Cross-Encoder Reranking** (`bm25` + rerank)
6. **Hybrid + Cross-Encoder Reranking** (`hybrid` + rerank)

---

## 3. Latency vs. Precision Trade-off

- **First-Stage Retrieval**: Low latency ($10-30\text{ ms}$), high recall across large corpus.
- **Second-Stage Reranking**: Moderate latency ($20-80\text{ ms}$ on 20 candidates), high precision re-ordering.
- **Combined Impact**: Maximizes prompt grounding quality while maintaining low total request latency.
