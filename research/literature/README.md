# RAGForge Research Literature Inventory

This directory contains the authoritative, peer-reviewed literature database that grounds the research methodology, system design, and experimental baseline of **RAGForge**.

---

## Literature Overview Table

| ID | Title | Venue / Year | Primary Technique | RAGForge Application |
|---|---|:---:|---|---|
| `lewis2020rag` | *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks* | NeurIPS 2020 | Non-Parametric Memory RAG | Core RAG Architecture |
| `karpukhin2020dpr` | *Dense Passage Retrieval for Open-Domain Question Answering* | EMNLP 2020 | Dual-Encoder Bi-Encoder | Phase 5 Dense Retrieval |
| `robertson2009bm25` | *The Probabilistic Relevance Framework: BM25 and Beyond* | FnTIR 2009 | Probabilistic Term Weighting | Phase 7 BM25 Sparse Retrieval |
| `cormack2009rrf` | *Reciprocal Rank Fusion Outperforms Rank-With-Combination Methods* | SIGIR 2009 | Rank Aggregation | Phase 7 Hybrid RRF Fusion |
| `nogueira2019rerank` | *Passage Re-ranking with BERT* | arXiv 2019 | Joint Attention Cross-Encoder | Phase 8 CrossEncoder Reranking |
| `jeong2024adaptive` | *Adaptive-RAG: Learning to Adapt Retrieval-Augmented Generation...* | NAACL 2024 | Dynamic Strategy Routing | Phase 9 Adaptive RAG Router |
| `asai2024selfrag` | *Self-RAG: Learning to Retrieve, Generate, and Critique...* | ICLR 2024 | Grounding Self-Reflection | Phase 10 Answer Verification |
| `gao2023rag_survey` | *Retrieval-Augmented Generation for Large Language Models: A Survey* | arXiv 2023 | Modular RAG Taxonomy | Modular System Taxonomy |
| `xu2023recomp` | *RECOMP: Improving Retrieval-Augmented LMs with Context Compression...* | EMNLP 2023 | Extractive Compression | Phase 10 Context Compression |
| `gao2023hyde` | *Precise Zero-Shot Dense Retrieval without Relevance Labels (HyDE)* | ACL 2023 | Hypothetical Document Embeddings | Phase 12 Advanced HyDE |

---

## Machine-Readable Database
The complete JSON bibliographic records, including author lists, DOIs, URLs, and key findings, are stored in [`inventory.json`](inventory.json).
