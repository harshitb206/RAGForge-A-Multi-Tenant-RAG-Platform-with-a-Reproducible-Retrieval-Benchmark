# RAGForge

A multi-tenant Retrieval-Augmented Generation backend with a Next.js dashboard, built to compare retrieval strategies under identical conditions: dense, BM25, hybrid (RRF), cross-encoder reranking, and a rule-based adaptive router.

Everything here is measured by running the real pipeline. See [Benchmarks](#benchmarks) to reproduce the numbers on a public dataset.

## What it does

| Area | Implementation |
|---|---|
| Tenancy | Every row, vector collection, BM25 index and cache entry is scoped by `workspace_id`; JWT and API-key auth |
| Dense retrieval | `all-MiniLM-L6-v2` embeddings (Sentence-Transformers) stored in ChromaDB, one collection per workspace |
| Sparse retrieval | `BM25Okapi` with a per-workspace in-memory index cache |
| Hybrid | Dense + BM25 merged with Reciprocal Rank Fusion (k = 60) |
| Reranking | Cross-encoder `ms-marco-MiniLM-L-6-v2` over the top candidates |
| Adaptive routing | Rule-based `QueryAnalyzer` (keyword / semantic / hybrid / ambiguous) and `AdaptivePolicy` pick a strategy and whether to rerank |
| Compression | Extractive: keeps the query-relevant sentences of each retrieved chunk |
| Verification | Lexical grounding check: claim-level token and entity overlap against the retrieved context (not an NLI or LLM judge) |
| Caching | Exact + semantic response cache, off by default (`SEMANTIC_CACHE_ENABLED`) |
| Platform | FastAPI, async SQLAlchemy, 12 Alembic migrations, Redis rate limiting, structured logs, Docker Compose deployment |

```
query -> auth + workspace guard -> [cache] -> router -> dense | bm25 | hybrid(RRF)
      -> [cross-encoder rerank] -> [compression] -> LLM (Gemini / OpenAI / mock) -> [verification] -> answer + citations
```

## Quick start

```bash
cp .env.example .env             # then set SECRET_KEY / JWT_SECRET_KEY / POSTGRES_PASSWORD
make infra-up                    # PostgreSQL + Redis via Docker
make backend-setup
cd backend && source .venv/bin/activate && alembic upgrade head && cd ..
make backend-dev                 # API on :8000
make frontend-setup && make frontend-dev   # dashboard on :3000
```

Production: `docker compose -f docker-compose.prod.yml up -d --build`. The app refuses to start with `ENVIRONMENT=production` and a default or short secret, and the compose file requires `POSTGRES_PASSWORD`, `SECRET_KEY` and `JWT_SECRET_KEY` to be set.

## Tests

```bash
make backend-test     # API, isolation, security, retrieval and evaluation tests
make bench-test       # benchmark harness: metric unit tests + end-to-end smoke test
```

The backend tests write only to temporary directories.

## Benchmarks

`bench/` evaluates the retrieval stack on any [BEIR](https://github.com/beir-cellar/beir)-format dataset using RAGForge's own `DenseRetriever`, `BM25Retriever`, `HybridRetriever`, cross-encoder reranker and adaptive router. No retrieval, latency or metric is simulated.

```bash
make bench-data DATASET=scifact    # downloads ~3 MB
make bench DATASET=scifact         # writes bench/results/scifact-<timestamp>.{json,md}
```

It reports nDCG@10, Recall@10 and MRR@10 with bootstrap confidence intervals, p50/p95 end-to-end latency, the adaptive router's routing distribution, and paired significance tests (for example adaptive vs. hybrid+rerank). Method, definitions and limitations are in [`bench/README.md`](bench/README.md).

## Known limitations

- The verifier and compressor are lexical heuristics; they have not been validated against human labels.
- The adaptive router is rule-based; whether it beats a fixed pipeline is an empirical question that the benchmark answers per dataset.
- Documents are chunked by size; the benchmark indexes one passage per document, so it does not exercise the chunker.
- End-to-end answer quality (LLM generation) is not part of the retrieval benchmark.
