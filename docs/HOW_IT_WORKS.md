# How RAGForge works

Read this top to bottom once; every section maps to a file you can open.

## 1. The idea in one paragraph

An LLM only knows what is in its prompt. RAG (retrieval-augmented generation) fetches the few passages of your documents that are relevant to a question, puts them in the prompt, and asks the LLM to answer from them, with citations. The hard part is **retrieval**: finding the right passages. RAGForge implements several retrieval strategies behind one interface so they can be compared fairly.

## 2. Two flows

### A. Ingestion (document in)

`services/ingestion_service.py`

```
upload -> safe storage -> parse (PDF/DOCX/TXT/MD) -> chunk (size 800, overlap 120)
       -> save chunks in Postgres -> embed chunks -> write vectors to ChromaDB (collection per workspace)
```

- Chunking splits a document into overlapping pieces, because an embedding of a whole book is too blurry to match a question.
- An **embedding** is a vector (384 numbers for MiniLM) where similar meanings land close together.
- Postgres holds the text and metadata; ChromaDB holds the vectors. Both are keyed by `workspace_id`, which is how tenants stay isolated.

### B. Query (question in)

`rag/service.py -> execute_query`

```
1  authorise: is this user a member of the workspace?
2  cache lookup (exact match, then semantic similarity)          [off by default]
3  choose strategy: fixed (dense | bm25 | hybrid) or adaptive router
4  optional query rewriting: HyDE / multi-query                  [off by default]
5  RETRIEVE candidates  (20 if reranking, else final_top_k)
6  RERANK with cross-encoder -> final_top_k                      [optional]
7  COMPRESS: keep query-relevant sentences                       [optional]
8  build context string -> LLM generates answer (Gemini / OpenAI / mock)
9  VERIFY: lexical grounding check, one retry with a stricter prompt  [optional]
10 return answer + citations + a performance trace; write a QueryLog row; store in cache
```

Steps 5-6 are what the benchmark measures.

## 3. The retrievers (`rag/retrieval/`)

| strategy | how it finds passages | good at | bad at |
|---|---|---|---|
| **dense** | embed the query, nearest vectors in ChromaDB | paraphrases, concepts ("how do tokens expire") | exact IDs, rare terms, acronyms |
| **bm25** | word statistics: rare words that appear in a passage count more (`BM25Okapi`) | exact terms, names, codes | synonyms, paraphrase |
| **hybrid** | run both, merge with **Reciprocal Rank Fusion** | usually the best of both | slightly slower |

**RRF** in one line: each list gives a passage the score `1 / (60 + rank)`; scores are summed per passage across lists. A passage ranked high by *both* wins, and nothing needs score normalisation (BM25 and cosine scores are not comparable, ranks are). See `fusion.py`.

**Cross-encoder reranking** (`rag/reranking/cross_encoder.py`): the first-stage retrievers score the query and passage *separately*. A cross-encoder reads them *together* and outputs one relevance score: more accurate, but one model call per candidate, so it is only applied to the top 20.

## 4. The adaptive router (`rag/adaptive/`)

No LLM involved. `QueryAnalyzer` looks at the query text (length, question words, quoted strings, camelCase/snake_case tokens, acronyms such as JWT or RRF, ambiguous pronouns) and returns a type plus a confidence. `AdaptivePolicy` is then a lookup table:

| query type | strategy | rerank | candidates |
|---|---|---|---|
| keyword | bm25 | no | 10 |
| semantic | dense | no | 10 |
| hybrid | hybrid | yes | 10 |
| ambiguous | hybrid | yes | 20 |
| confidence < 0.60 | dense (default) | no | 10 |

The idea: pay for reranking only when the query looks like it needs it. Whether this actually beats always using hybrid+rerank is **an empirical question**, which is exactly what the benchmark answers.

## 5. The benchmark flow (`bench/`)

```
load BEIR dataset (corpus, queries, relevance judgements)
  -> index: embed all documents -> ChromaDB (temp dir); build BM25 index
  -> for each config (bm25, dense, hybrid, *_rerank, adaptive):
        for each query: run the real retriever, time it, record the ranked document ids
        score against the judgements: nDCG@10, Recall@10, MRR@10
  -> bootstrap confidence intervals, paired comparisons, write results to bench/results/
```

How to read the metrics:

- **nDCG@10**: "are the relevant documents near the top of the first 10?" 1.0 is perfect. The headline metric.
- **Recall@10**: what fraction of all relevant documents appear in the top 10.
- **MRR@10**: how high the *first* relevant document is (1/rank).
- **95% CI**: the plausible range of the true average if you sampled different queries. If two configs' CIs overlap heavily, don't claim one is better.
- **Paired comparison**: same queries, difference per query. "significant: yes" means the improvement is not explained by noise.
- **p50 / p95 latency**: median and slow-tail time for one query, including embedding the query and reranking.

### Tuning knobs (`core/config.py`; defaults are the SciFact-tuned values, original values in brackets)

| setting | what it changes | why it can help |
|---|---|---|
| `BM25_ANALYZER=english` [basic] | drops stop-words and stems words (Porter2), so "regulates" matches "regulation" | exact-token BM25 misses inflected forms common in scientific text |
| `HYBRID_FETCH_K=100` [20] | how many candidates each retriever feeds into fusion | a relevant abstract ranked 25th by one retriever and 3rd by the other is lost at depth 20 |
| `RRF_BM25_WEIGHT=1.5` [1.0] / `RRF_DENSE_WEIGHT` | scales one retriever's votes in the fusion | lets the stronger retriever for your data count more |
| `HYBRID_RRF_K=10` [60] | how sharply fusion favours top ranks (small k = top ranks dominate); `RRF_K` still governs multi-query fusion | |
| `SENTENCE_TRANSFORMER_MODEL` + prefixes + `EMBEDDING_MAX_SEQ_LENGTH` | the embedding model | larger or retrieval-trained models; MiniLM truncates at 256 tokens |

`python -m bench.sweep` searches these settings on the train split and reports the held-out test result (see `bench/README.md`).

## 6. Questions you should be able to answer

**Why hybrid instead of dense only?** Dense misses exact terms and rare tokens; BM25 misses paraphrase. Fusing ranks recovers both. Say what the benchmark showed on your dataset, not what the literature says.

**Why rerank only 20 candidates?** A cross-encoder costs one forward pass per pair. Reranking everything is too slow; the first stage only needs to get relevant passages *into* the top 20 (that is recall), and the reranker fixes their order.

**Why RRF rather than adding scores?** Scores from BM25 and cosine similarity are on different scales; ranks are comparable.

**How do you keep tenants isolated?** `workspace_id` on every row, one Chroma collection per workspace, per-workspace BM25 cache, cache keys include workspace; there are isolation tests under `backend/tests/security`.

**What are the limits of your evaluation?** Retrieval only, one or two public datasets, passages are short and unchunked, small models. Generation quality, the verifier and the compressor are not validated against human labels.

**What would you do next?** Replace the lexical verifier with an NLI model, evaluate end-to-end answer quality with a labelled set, test a learned router instead of rules.

**Is the adaptive router a contribution?** Describe it as a rule-based router you evaluated, and report what the paired comparison shows. If it does not beat the fixed pipeline, say so and say what it does buy (e.g., latency saved per query type).

**How did you improve on the baseline without overfitting?** I tuned on BEIR's train queries and reported only on the held-out test queries, with a paired bootstrap on the per-query difference. The sweep refuses to run if the splits overlap, and a test checks that its fast path ranks exactly like the live `HybridRetriever`.

## 7. Where to look when something breaks

| symptom | look at |
|---|---|
| benchmark says "Reranker fell back" | the model failed to load or predict; check the logged `cross_encoder_prediction_error` |
| dense results empty | embedding model not downloaded, or wrong workspace id |
| API 500 on start | Postgres not up (`make infra-up`) or migrations not applied (`alembic upgrade head`) |
| production refuses to boot | secrets still default; see `.env.example` |
