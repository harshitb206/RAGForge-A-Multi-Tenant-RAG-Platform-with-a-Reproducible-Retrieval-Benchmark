# RAGForge Research Notes: Dense vs. BM25 vs. Hybrid (RRF) Retrieval

## Abstract & Research Overview

Retrieval-Augmented Generation (RAG) relies on retrieving the most relevant document passages from a knowledge base to ground Large Language Model (LLM) responses. Single-modality retrievers possess distinct strengths and failure modes:

1. **Dense Retrieval (Semantic Search)**: Embeds queries and documents into a shared vector space (e.g., via `all-MiniLM-L6-v2`) and measures cosine distance. Excellent at capturing semantic intent, synonyms, and conceptual relationships, but vulnerable to missing exact domain terms, acronyms, product codes, or rare strings.
2. **Lexical Retrieval (BM25)**: Evaluates term frequency and inverse document frequency (`BM25Okapi`). Exceptional at exact keyword matching and domain vocabulary, but incapable of understanding semantic similarity or query paraphrasing.
3. **Hybrid Retrieval with Reciprocal Rank Fusion (RRF)**: Combines dense vector retrieval with lexical BM25 matching and fuses their ranked lists into a unified score matrix.

---

## 1. Reciprocal Rank Fusion (RRF) Mathematical Formulation

Given a set of retriever strategies $S = \{\text{dense}, \text{bm25}\}$ and a candidate chunk $d$:

$$RRF(d) = \sum_{s \in S} \frac{1}{k + r_s(d)}$$

Where:
- $r_s(d)$ is the 1-based ordinal rank of chunk $d$ in retriever $s$'s results list (e.g., $1, 2, 3, \dots$).
- $k$ is a constant scaling parameter set to **$60$** (following empirical findings by Cormack et al., 2009).
- If chunk $d$ is not present in retriever $s$'s top results, its term $\frac{1}{k + r_s(d)}$ is evaluated as $0$.

### Advantages of Rank-Based Fusion over Raw Score Summation:
- **Distribution Independence**: Dense cosine similarity (bounded $[0, 1]$) and BM25 scores (unbounded $[0, \infty)$) operate on incompatible numerical scales. Adding raw scores distorts retrieval weights.
- **Outlier Immunity**: Extreme BM25 scores on short documents cannot skew the top rankings.
- **Parameter Stability**: Constant $k=60$ provides robust, parameter-free performance across diverse query distributions.

---

## 2. Comparative Retrieval Analysis

| Dimension | Dense Retrieval | BM25 Lexical | Hybrid (RRF) |
|---|---|---|---|
| **Matching Paradigm** | High-dimensional embedding distance | Term frequency / Inverse document frequency | Combined rank score fusion |
| **Strengths** | Paraphrase tolerance, semantic similarity, concept matching | Exact keyword matching, technical codes, proper nouns | Best of both worlds, zero-drop coverage |
| **Weaknesses** | Poor at exact serial numbers/code matching | Synonyms missed, sensitive to phrasing | Slightly higher retrieval latency |
| **Rank Fusion Scale** | Cosine similarity $0.0 \dots 1.0$ | BM25 score $0.0 \dots \infty$ | RRF score $0.0 \dots 0.033$ |

---

## 3. RAGForge Implementation Architecture

- **`BM25Retriever`**: Uses `rank_bm25` `BM25Okapi` over tokenized document chunks fetched from PostgreSQL, strictly isolated per workspace.
- **`DenseRetriever`**: Uses `SentenceTransformerEmbeddingProvider` (`all-MiniLM-L6-v2`) and `ChromaVectorStore`.
- **`HybridRetriever`**: Runs `DenseRetriever` and `BM25Retriever` concurrently, then passes both ranked candidate lists to `ReciprocalRankFusion(k=60)`.
- **Workspace Isolation**: Database queries and ChromaDB metadata filters strictly enforce tenant isolation across all strategies.
