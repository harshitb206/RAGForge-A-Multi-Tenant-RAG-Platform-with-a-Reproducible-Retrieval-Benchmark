"""Benchmark pipelines built from RAGForge's own retrieval components.

Nothing here simulates retrieval. Every configuration calls the same classes the API uses:

    dense    -> app.rag.retrieval.dense.DenseRetriever (ChromaDB + embedding provider)
    bm25     -> app.rag.retrieval.bm25.BM25Retriever   (BM25Okapi, app tokenizer)
    hybrid   -> app.rag.retrieval.hybrid.HybridRetriever (dense + BM25 fused with RRF)
    *_rerank -> app.rag.reranking cross-encoder over the top RERANK_CANDIDATES results
    adaptive -> app.rag.adaptive QueryAnalyzer + AdaptivePolicy choose a plan per query

The only thing the harness does itself is indexing a BEIR corpus (one document = one chunk,
no chunking, so ids map 1:1) and, for BM25, pre-populating the retriever's in-memory index
cache so it doesn't need a Postgres session.
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Sequence

from rank_bm25 import BM25Okapi

from app.providers.vector.chroma import ChromaVectorStore
from app.rag.adaptive.analyzer import QueryAnalyzer
from app.rag.adaptive.policy import AdaptivePolicy
from app.rag.retrieval import bm25 as bm25_module
from app.rag.retrieval.bm25 import BM25Retriever, BM25WorkspaceIndex
from app.core.config import settings
from app.rag.retrieval.dense import DenseRetriever
from app.rag.retrieval.fusion import ReciprocalRankFusion
from app.rag.retrieval.hybrid import HybridRetriever

from bench.datasets import Dataset

NAMESPACE = uuid.UUID("6f1a3c52-6c0e-4c55-9d0e-2b7a1d8c4e10")
WORKSPACE_ID = uuid.UUID("00000000-0000-0000-0000-00000000be9c")

CONFIGS = ["bm25", "dense", "hybrid", "bm25_rerank", "dense_rerank", "hybrid_rerank", "adaptive"]


class QueryCachingEmbedder:
    """Wraps an embedder and memoises query vectors, so a sweep embeds each query once."""

    def __init__(self, inner: Any):
        self.inner = inner
        self._cache: Dict[str, List[float]] = {}

    def __getattr__(self, name: str) -> Any:  # model_name, get_dimension, embed_documents, ...
        return getattr(self.inner, name)

    async def embed_query(self, text: str) -> List[float]:
        if text not in self._cache:
            self._cache[text] = await self.inner.embed_query(text)
        return self._cache[text]


@dataclass(frozen=True)
class HybridVariant:
    """One point in the hybrid-retrieval tuning grid. Defaults reproduce the original behaviour."""
    analyzer: str = "basic"
    fetch_k: int = 0          # 0 = legacy depth max(2 * top_k, HYBRID_DENSE_TOP_K)
    bm25_weight: float = 1.0
    dense_weight: float = 1.0
    rrf_k: int = 60

    @property
    def label(self) -> str:
        fetch = "legacy" if self.fetch_k == 0 else str(self.fetch_k)
        return f"analyzer={self.analyzer} fetch_k={fetch} bm25_w={self.bm25_weight:g} rrf_k={self.rrf_k}"


@dataclass
class Candidates:
    """Deep ranked candidate lists for one query: dense plus one BM25 list per analyzer."""
    dense: List[Any]
    bm25: Dict[str, List[Any]]


@dataclass
class QueryResult:
    doc_ids: List[str]
    latency_ms: float
    route: Optional[str] = None  # adaptive only: "<query_type>->{strategy}[+rerank]"


@dataclass
class Engine:
    dataset: Dataset
    embedder: Any
    reranker: Any
    workdir: Path
    top_k: int = 10
    rerank_candidates: int = 20
    bm25_analyzer: str = "basic"  # BM25 analyzer used by the bm25 / hybrid / adaptive configs
    hybrid_fetch_k: int = 0
    rrf_bm25_weight: float = 1.0
    rrf_k: int = 60               # Engine defaults are the ORIGINAL settings; callers opt in to tuned ones
    index_stats: Dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.vector_store = ChromaVectorStore(persist_dir=str(self.workdir / "chroma"))
        self.dense = DenseRetriever(embedding_provider=self.embedder, vector_store=self.vector_store)
        self.bm25 = BM25Retriever(analyzer=self.bm25_analyzer)
        self._bm25_by_analyzer: Dict[str, BM25Retriever] = {self.bm25_analyzer: self.bm25}
        self._ids: List[str] = []
        self._texts: List[str] = []
        self._uuids: List[uuid.UUID] = []
        self.hybrid = HybridRetriever(
            dense_retriever=self.dense,
            bm25_retriever=self.bm25,
            rrf_fusion=ReciprocalRankFusion(k=self.rrf_k, bm25_weight=self.rrf_bm25_weight),
            fetch_k=self.hybrid_fetch_k,
        )
        self.analyzer = QueryAnalyzer()
        self.policy = AdaptivePolicy()

    # ------------------------------------------------------------------ indexing
    async def build_index(self, batch_size: int = 512) -> None:
        ids = list(self.dataset.corpus.keys())
        texts = [self.dataset.corpus[i] for i in ids]
        chunk_uuids = [uuid.uuid5(NAMESPACE, i) for i in ids]

        t0 = time.perf_counter()
        for start in range(0, len(ids), batch_size):
            sl = slice(start, start + batch_size)
            embeddings = await self.embedder.embed_documents(texts[sl])
            await self.vector_store.add_chunks(
                workspace_id=WORKSPACE_ID,
                document_id=chunk_uuids[sl][0],
                chunk_ids=chunk_uuids[sl],
                texts=texts[sl],
                embeddings=embeddings,
                # per-chunk metadata overrides the batch-level document_id inside add_chunks
                metadatas=[
                    {"document_id": str(cu), "original_filename": did, "chunk_index": 0, "page_number": 1}
                    for cu, did in zip(chunk_uuids[sl], ids[sl])
                ],
            )
            print(f"  dense index: {min(start + batch_size, len(ids))}/{len(ids)}", end="\r", flush=True)
        self.index_stats["dense_index_seconds"] = time.perf_counter() - t0

        self._ids, self._texts, self._uuids = ids, texts, chunk_uuids
        self.ensure_bm25(self.bm25_analyzer)
        self.index_stats["documents"] = len(ids)
        print()

    def ensure_bm25(self, analyzer: str) -> BM25Retriever:
        """Build (once) the in-memory BM25 index for an analyzer and return its retriever."""
        retriever = self._bm25_by_analyzer.get(analyzer)
        if retriever is None:
            retriever = self._bm25_by_analyzer[analyzer] = BM25Retriever(analyzer=analyzer)
        key = retriever.cache_key(WORKSPACE_ID)
        if key not in bm25_module._BM25_INDEX_CACHE:
            t0 = time.perf_counter()
            tokenised = [retriever._tokenize(t) for t in self._texts]
            chunks = [
                SimpleNamespace(id=cu, document_id=cu, content=t, page_number=1, chunk_index=0)
                for cu, t in zip(self._uuids, self._texts)
            ]
            bm25_module._BM25_INDEX_CACHE[key] = BM25WorkspaceIndex(BM25Okapi(tokenised), chunks, self._ids)
            stat = "bm25_index_seconds" if analyzer == self.bm25_analyzer else f"bm25_index_seconds[{analyzer}]"
            self.index_stats[stat] = time.perf_counter() - t0
        return retriever

    # ------------------------------------------------------------------ tuning support
    async def collect_candidates(self, query: str, depth: int, analyzers: Sequence[str]) -> Candidates:
        """Retrieve deep dense and BM25 lists once, so many fusion variants can be scored cheaply."""
        dense = await self.dense.retrieve(workspace_id=WORKSPACE_ID, query=query, top_k=depth, db_session=None)
        bm25 = {
            a: await self.ensure_bm25(a).retrieve(workspace_id=WORKSPACE_ID, query=query, top_k=depth, db_session=None)
            for a in analyzers
        }
        return Candidates(dense, bm25)

    @staticmethod
    def fuse_variant(cands: Candidates, variant: HybridVariant, top_k: int = 10) -> List[str]:
        """Rank documents for one variant using the app's own RRF class on truncated candidate lists.

        Truncating a deep list to the fusion depth gives the same lists HybridRetriever would fetch
        with that depth (verified by a test), so this matches production behaviour.
        """
        depth = HybridRetriever.fetch_depth(top_k, variant.fetch_k)
        fusion = ReciprocalRankFusion(k=variant.rrf_k, dense_weight=variant.dense_weight, bm25_weight=variant.bm25_weight)
        fused = fusion.fuse(cands.dense[:depth], cands.bm25[variant.analyzer][:depth], top_k=top_k)
        return [c.document_name for c in fused]

    # ------------------------------------------------------------------ querying
    async def _retrieve(self, strategy: str, query: str, top_k: int):
        retriever = {"dense": self.dense, "bm25": self.bm25, "hybrid": self.hybrid}[strategy]
        return await retriever.retrieve(workspace_id=WORKSPACE_ID, query=query, top_k=top_k, db_session=None)

    def _rerank(self, query: str, chunks):
        reranked = self.reranker.rerank(query, chunks, top_k=self.top_k)
        # LocalCrossEncoderReranker swallows model errors and returns the input order unchanged.
        # Scores are only attached on success, so a missing score means the run would be silently invalid.
        if reranked and any(c.rerank_score is None for c in reranked):
            raise RuntimeError("Reranker fell back to the unreranked order (see 'cross_encoder_prediction_error' log).")
        return reranked

    async def run_query(self, config: str, query: str) -> QueryResult:
        t0 = time.perf_counter()
        route = None

        if config == "adaptive":
            plan = self.policy.create_plan(self.analyzer.analyze(query))
            fetch = max(plan.candidate_top_k, self.rerank_candidates) if plan.reranking_enabled else max(plan.candidate_top_k, self.top_k)
            chunks = await self._retrieve(plan.strategy, query, fetch)
            chunks = self._rerank(query, chunks) if plan.reranking_enabled else chunks[: self.top_k]
            route = f"{plan.query_type.value}->{plan.strategy}{'+rerank' if plan.reranking_enabled else ''}"
        else:
            strategy, _, suffix = config.partition("_")
            if suffix == "rerank":
                chunks = self._rerank(query, await self._retrieve(strategy, query, self.rerank_candidates))
            else:
                chunks = (await self._retrieve(strategy, query, self.top_k))[: self.top_k]

        latency_ms = (time.perf_counter() - t0) * 1000.0
        return QueryResult([c.document_name for c in chunks], latency_ms, route)
