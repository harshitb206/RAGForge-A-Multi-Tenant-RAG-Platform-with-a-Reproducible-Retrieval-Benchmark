# Phase 12 — Advanced RAG Techniques Specification

## 1. Overview
Phase 12 introduces **Advanced RAG Techniques** into RAGForge, transforming the retrieval pipeline from single-step semantic/lexical lookup into a multi-perspective, structure-aware, and contextual search engine.

The module provides **6 modular, independently configurable, observable, and research-grade techniques**:
1. **Query Rewriting**: Reformulates underspecified or noisy user queries into self-contained, domain-explicit search queries.
2. **Query Expansion**: Generates synonym-enriched and domain-related query variations.
3. **Multi-Query Retrieval**: Breaks queries into multi-perspective sub-queries and fuses candidate pools via Reciprocal Rank Fusion (RRF).
4. **HyDE (Hypothetical Document Embeddings)**: Generates hypothetical answer passages to query vector space with dense passage embeddings while enforcing strict citation isolation.
5. **Parent-Child Retrieval**: Links granular child chunks (e.g., 200 tokens) for high vector search precision to larger parent context windows (e.g., 1000 tokens) for LLM generation.
6. **Contextual Chunking**: Prepends document title, section headings, and page metadata to chunk text prior to embedding and indexing.

All techniques preserve **100% backward compatibility** (default `ADVANCED_RAG_ENABLED=false` preserves Phase 1–11 baseline behavior) and respect **workspace isolation**.

---

## 2. Architecture & Pipeline Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant API as FastAPI Router
    participant Service as RAGService
    participant AdvPipe as AdvancedRAGPipeline
    participant MultiQ as MultiQueryRetriever
    participant HyDE as HyDEGenerator
    participant Retr as Hybrid/AdaptiveRetriever
    participant PC as ParentChildRetriever
    participant Rerank as CrossEncoderReranker
    participant LLM as BaselineGenerator

    User->>API: POST /rag/query (query, workspace_id, advanced_rag)
    API->>Service: execute_query()
    Service->>AdvPipe: process_query(query, config)
    
    alt Query Rewriting Enabled
        AdvPipe->>AdvPipe: rewriter.rewrite(query)
    end

    alt Query Expansion Enabled
        AdvPipe->>AdvPipe: expander.expand(query)
    end

    alt Multi-Query Enabled
        AdvPipe->>MultiQ: generate_queries(query)
    end

    alt HyDE Enabled
        AdvPipe->>HyDE: generate_hypothetical_document(query)
    end

    AdvPipe-->>Service: (rewritten_query, expanded_queries, hyde_result, adv_metadata)

    Service->>Retr: retrieve_candidates(multi_queries / hyde_embedding)
    Retr-->>Service: candidate_chunks

    alt Parent-Child Reconstruction Enabled
        Service->>PC: reconstruct_parent_context(candidate_chunks)
        PC-->>Service: parent_context_chunks
    end

    alt Reranking Enabled
        Service->>Rerank: rerank(query, chunks)
        Rerank-->>Service: reranked_chunks
    end

    Service->>LLM: generate_answer(query, context_chunks)
    LLM-->>Service: answer

    Service-->>API: RAGQueryResponse (answer, sources, advanced_metadata)
    API-->>User: JSON Response
```

---

## 3. Techniques & Specifications

### 3.1 Query Rewriting
- **Purpose**: Cleans ungrammatical, incomplete, or conversational prompts before retrieval.
- **Provider**: Delegates to configured LLM provider (`gemini` or `mock`).
- **Fallback**: On LLM rate limit or error, returns original query with `rewritten: False`.

### 3.2 Query Expansion
- **Purpose**: Expands single queries into $N$ synonym-rich variations ($N \le 10$).
- **Output**: `QueryExpansionResult` containing `expanded_queries`.

### 3.3 Multi-Query Retrieval & RRF Fusion
- **Purpose**: Generates multi-perspective sub-queries, executes retrieval across all sub-queries, and merges candidate lists.
- **Fusion Method**: Extends `ReciprocalRankFusion.fuse_multiple` ($k=60$) across $M$ candidate lists to construct a unified ranked candidate pool.

### 3.4 HyDE (Hypothetical Document Embeddings)
- **Purpose**: Generates a hypothetical target document answer to bridge the query-document vocabulary gap.
- **Strict Citation Isolation Rule**: Generated HyDE text is used **exclusively** for dense vector similarity retrieval assistance. HyDE text is **never** added to prompt context, cited as source evidence, or returned in `sources`.

### 3.5 Parent-Child Retrieval
- **Indexing**: Small child chunks (e.g. 200 tokens) store a foreign key `parent_chunk_id` pointing to 1000-token parent chunks.
- **Reconstruction**: `ParentChildRetriever` fetches full parent chunk text when child chunks are retrieved, replacing child text in LLM prompt context while preserving original chunk citations.

### 3.6 Contextual Chunking
- **Preprocessing**: `ContextualChunkBuilder` prepends structural metadata (`[Document: title | Section: heading | Page: #]`) to chunk text prior to embedding.
- **Effect**: Prevents isolated chunks from losing document context during vector indexing.

---

## 4. Configuration & Feature Flags

| Flag / Setting | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `ADVANCED_RAG_ENABLED` | `bool` | `False` | Global master toggle for Phase 12 techniques |
| `QUERY_REWRITING_ENABLED` | `bool` | `False` | Enable LLM query reformulation |
| `QUERY_EXPANSION_ENABLED` | `bool` | `False` | Enable query term expansion |
| `QUERY_EXPANSION_COUNT` | `int` | `3` | Number of query expansion variations |
| `MULTI_QUERY_ENABLED` | `bool` | `False` | Enable multi-query generation & RRF fusion |
| `MULTI_QUERY_COUNT` | `int` | `3` | Number of sub-queries generated |
| `HYDE_ENABLED` | `bool` | `False` | Enable hypothetical document embeddings |
| `PARENT_CHILD_ENABLED` | `bool` | `False` | Enable parent-child context reconstruction |
| `CONTEXTUAL_RETRIEVAL_ENABLED` | `bool` | `False` | Enable contextual chunk prepending |

---

## 5. Database Schema & Migration

Alembic migration `010_advanced_rag.py` adds the following columns:

### `document_chunks` table:
- `parent_chunk_id` (`UUID`, nullable, foreign key to `document_chunks.id`)
- `is_parent` (`BOOLEAN`, default `False`)
- `contextual_content` (`VARCHAR`, nullable)

### `query_logs` table:
- `advanced_rag_enabled` (`BOOLEAN`)
- `query_rewriting_enabled` (`BOOLEAN`)
- `rewritten_query` (`VARCHAR`)
- `query_expansion_enabled` (`BOOLEAN`)
- `multi_query_enabled` (`BOOLEAN`)
- `multi_query_count` (`INTEGER`)
- `hyde_enabled` (`BOOLEAN`)
- `hyde_document` (`VARCHAR`)
- `parent_child_enabled` (`BOOLEAN`)
- `contextual_retrieval_enabled` (`BOOLEAN`)
- `transformation_latency_ms` (`FLOAT`)

---

## 6. Empirical Verification & Benchmark Experiments

### Automated Test Coverage
- **100/100 pytest unit & integration tests passing** (`100 passed in 13.49s`).
- Next.js production build (`npm run build`) passed with **0 errors**.

### Real-World Integration Smoke Test
- Executed `scratch/phase12_realworld_smoke_test.py` against PostgreSQL and ChromaDB.
- Tested across **6 query types**: `KEYWORD`, `SEMANTIC`, `AMBIGUOUS`, `MULTI-HOP`, `TERMINOLOGY-HEAVY`, and `CONTEXT-DEPENDENT`.

### Benchmark Experiment Comparison

| Metric | Baseline Hybrid RAG | Advanced RAG Full Pipeline |
| :--- | :--- | :--- |
| **Status** | `COMPLETED` | `COMPLETED` |
| **Sample Size** | 3 / 3 valid questions | 3 / 3 valid questions |
| **MRR (Mean Reciprocal Rank)** | 0.8333 | 0.7778 |
| **Precision@1** | 0.6667 | 0.6667 |
| **Recall@5** | 1.0000 | 1.0000 |
| **NDCG@5** | 0.8770 | 0.8333 |
| **Avg Latency** | 39.97 ms | 67.82 ms |

> [!NOTE]
> Advanced RAG transformation adds ~27 ms of query processing latency for multi-query and HyDE generation while maintaining 100% Recall@5.
