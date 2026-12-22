# Retrieval benchmark

Measures RAGForge's retrieval configurations on a BEIR-format dataset, using the application's own components.

## Run

```bash
make bench-data DATASET=scifact     # or nfcorpus, fiqa, ...
make bench DATASET=scifact
```

First run downloads `all-MiniLM-L6-v2` and `cross-encoder/ms-marco-MiniLM-L-6-v2` from Hugging Face. Useful flags: `--configs bm25 hybrid adaptive`, `--max-queries 50` (quick check), `--rerank-candidates 20`, `--warmup 5`.

Output goes to `bench/results/<dataset>-<timestamp>.md` (table) and `.json` (everything, including routing counts and run metadata: git commit, hardware, model names, corpus SHA-256).

## Configurations

| name | what runs |
|---|---|
| `bm25`, `dense`, `hybrid` | the corresponding retriever, top 10 |
| `*_rerank` | retriever top 20 (`--rerank-candidates`), cross-encoder rerank, top 10 |
| `adaptive` | `QueryAnalyzer` + `AdaptivePolicy` choose strategy and whether to rerank per query; the harness only widens the final list to 10 so all configs are scored at the same depth |

## Tuning: `bench.sweep`

`run_benchmark` measures fixed configurations. `sweep` searches for better hybrid settings without cheating:

```bash
PYTHONPATH=backend:. python -m bench.sweep --dataset-dir bench/data/scifact                         # MiniLM only
PYTHONPATH=backend:. python -m bench.sweep --dataset-dir bench/data/scifact --embedding-presets minilm bge-small
```

1. Candidates are retrieved once per query (top 100 dense, top 100 BM25 per analyzer).
2. A grid of 90 variants is scored on the **train** queries (BEIR SciFact has 809): BM25 analyzer (`basic`/`english`), fusion depth (original/50/100), BM25 weight (0.5-2.0) and RRF `k` (10/30/60), using the app's own `ReciprocalRankFusion`. The `Engine` and sweep baseline are always the original settings; `run_benchmark` defaults to whatever the app is configured with.
3. The best variant by train nDCG@10 is chosen; the original settings win ties.
4. Only then are the original and chosen settings scored on the **test** queries, with a paired bootstrap on the difference.

A test asserts that this shortcut gives the same rankings as running `HybridRetriever` live. The sweep refuses to run if any query id is in both splits. Embedding presets (`bench/presets.py`) carry each model's required query/document prefixes and sequence length. The report ends with the `.env` lines for the best configuration; after applying them, run `make bench` for latency.

Caveats: the embedding models are used off the shelf, but some public models are trained on data that may overlap with SciFact-like tasks, so compare against published numbers cautiously. Tuning ~90 variants on 809 queries is low-risk for overfitting, which is why the test split is the number to quote.

## Method notes

- **Metrics**: nDCG@10 (linear gain, `log2(rank+1)` discount), Recall@10, MRR@10; same conventions as BEIR/pytrec_eval. Implemented in `bench/metrics.py` and unit-tested against hand calculations.
- **Confidence**: 95% percentile bootstrap over queries (2000 resamples, fixed seed). The comparison table uses a *paired* bootstrap on per-query nDCG, so "significant" means the CI of the difference excludes zero.
- **Latency**: wall-clock for one query through the full retrieval path (query embedding, search, fusion, reranking), single-threaded, sequential, after warm-up queries. Index build time is reported separately. Report the hardware alongside any number you quote; it is stored in the result file.
- **Indexing**: one BEIR document = one chunk (title + text). The harness embeds documents in batches, writes them to a temporary ChromaDB, and pre-populates the BM25 retriever's index cache so no Postgres is needed.
- **Embedding truncation**: MiniLM truncates inputs at 256 word-pieces; long documents are cut.

## Limitations to state when quoting results

- Retrieval only. It says nothing about answer quality, verification or compression.
- BEIR passages are short and unchunked, so the chunker and parent-child retrieval are not exercised.
- One dataset is one data point. Run at least two with different character (e.g. `scifact`, `fiqa`) before generalising.
- `tests/test_pipeline_smoke.py` uses a hashing embedder and an overlap reranker as test doubles to verify plumbing without network access. Those are never used by `run_benchmark.py`.
