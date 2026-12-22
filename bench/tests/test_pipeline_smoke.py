"""Plumbing test for the benchmark harness using deterministic test doubles.

The embedder and reranker here are NOT real models: they exist only so the harness
(indexing -> Chroma -> BM25 cache -> dense/bm25/hybrid/rerank/adaptive -> metrics) can be
verified without downloading anything. Real numbers come from `make bench`.
"""
import asyncio
import hashlib
import math
import re

import pytest

from bench.datasets import Dataset
from bench.metrics import ndcg_at_k
from bench.pipelines import CONFIGS, Engine

CORPUS = {
    "d1": "Reciprocal rank fusion merges BM25 and dense rankings using the constant 60.",
    "d2": "ChromaDB stores sentence embeddings for approximate nearest neighbour search.",
    "d3": "Cross encoders jointly score a query and passage for precise reranking.",
    "d4": "Alembic migrations version the PostgreSQL schema across deployments.",
    "d5": "JWT access tokens expire after sixty minutes and are signed with HS256.",
    "d6": "Redis backs the rate limiter and the semantic response cache.",
}
QUERIES = {"q1": "how does reciprocal rank fusion combine rankings", "q2": "which database stores embeddings", "q3": "JWT token expiry"}
QRELS = {"q1": {"d1": 1}, "q2": {"d2": 1}, "q3": {"d5": 1}}


def _tokens(text):
    return re.findall(r"\w+", text.lower())


class HashEmbedder:
    """Deterministic bag-of-words hashing embedder (test double)."""
    model_name = "test-double-hash-embedder"
    DIM = 128

    def _vec(self, text):
        v = [0.0] * self.DIM
        for t in _tokens(text):
            v[int(hashlib.md5(t.encode()).hexdigest(), 16) % self.DIM] += 1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

    async def embed_documents(self, texts):
        return [self._vec(t) for t in texts]

    async def embed_query(self, text):
        return self._vec(text)

    def get_dimension(self):
        return self.DIM


class OverlapReranker:
    """Orders candidates by query-token overlap (test double)."""
    model_name = "test-double-overlap-reranker"

    def rerank(self, query, chunks, top_k=5):
        q = set(_tokens(query))
        out = []
        for c in chunks:
            c = c.model_copy()
            c.rerank_score = float(len(q & set(_tokens(c.content))))
            out.append(c)
        return sorted(out, key=lambda c: c.rerank_score, reverse=True)[:top_k]


@pytest.fixture
def engine(tmp_path):
    from app.rag.retrieval import bm25 as bm25_module

    ds = Dataset("smoke", CORPUS, QUERIES, QRELS, "0" * 64)
    eng = Engine(ds, HashEmbedder(), OverlapReranker(), tmp_path, top_k=10, rerank_candidates=5)
    asyncio.run(eng.build_index())
    yield eng
    bm25_module._BM25_INDEX_CACHE.clear()


@pytest.mark.parametrize("config", CONFIGS)
def test_every_config_returns_known_document_ids(engine, config):
    for qid, text in QUERIES.items():
        res = asyncio.run(engine.run_query(config, text))
        assert res.doc_ids, f"{config} returned nothing for {qid}"
        assert set(res.doc_ids) <= set(CORPUS), "ids must map back to BEIR document ids"
        assert len(res.doc_ids) == len(set(res.doc_ids)), "no duplicate documents in a ranking"
        assert res.latency_ms > 0
        assert (res.route is not None) == (config == "adaptive")


@pytest.mark.parametrize("config", ["bm25", "hybrid", "hybrid_rerank", "adaptive"])
def test_lexically_clear_queries_rank_the_answer_first(engine, config):
    res = asyncio.run(engine.run_query(config, QUERIES["q3"]))
    assert res.doc_ids[0] == "d5"
    assert ndcg_at_k(res.doc_ids, QRELS["q3"], 10) == pytest.approx(1.0)


def test_index_is_built_from_the_real_components(engine):
    assert engine.index_stats["documents"] == len(CORPUS)
    assert engine.index_stats["dense_index_seconds"] > 0 and engine.index_stats["bm25_index_seconds"] > 0
