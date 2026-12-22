"""Run the RAGForge retrieval benchmark on a BEIR-format dataset.

    PYTHONPATH=backend python -m bench.run_benchmark --dataset-dir bench/data/scifact

Writes bench/results/<dataset>-<timestamp>.json and .md. Real embedding and cross-encoder
models are loaded from Hugging Face on first use (needs network once, then cached).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import platform
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import structlog

# Silence the app's per-query INFO logs before any app module logs anything.
structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(logging.WARNING))

from app.core.config import settings  # noqa: E402
from bench.datasets import load_beir  # noqa: E402
from bench.metrics import (  # noqa: E402
    bootstrap_ci, mrr_at_k, ndcg_at_k, paired_bootstrap_delta, percentile, recall_at_k,
)
from bench.pipelines import CONFIGS, Engine  # noqa: E402
from bench.presets import EMBEDDING_PRESETS, make_embedder  # noqa: E402
from app.rag.retrieval.text_analysis import ANALYZERS  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
K = 10  # nDCG/MRR are reported @10, and the engine returns 10 results


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


async def evaluate(engine: Engine, configs: List[str], warmup: int, k: int) -> Dict[str, Any]:
    queries = engine.dataset.queries
    qids = list(queries.keys())
    out: Dict[str, Any] = {}

    for config in configs:
        print(f"[{config}] {len(qids)} queries")
        for qid in qids[:warmup]:  # load models / warm caches; not scored
            await engine.run_query(config, queries[qid])

        per_query = {"ndcg@10": [], f"recall@{k}": [], "mrr@10": []}
        latencies: List[float] = []
        routes: Counter = Counter()
        for qid in qids:
            res = await engine.run_query(config, queries[qid])
            qrels = engine.dataset.qrels[qid]
            per_query["ndcg@10"].append(ndcg_at_k(res.doc_ids, qrels, 10))
            per_query[f"recall@{k}"].append(recall_at_k(res.doc_ids, qrels, k))
            per_query["mrr@10"].append(mrr_at_k(res.doc_ids, qrels, 10))
            latencies.append(res.latency_ms)
            if res.route:
                routes[res.route] += 1

        n = len(qids)
        out[config] = {
            "n_queries": n,
            "metrics": {m: sum(v) / n for m, v in per_query.items()},
            "ndcg@10_ci95": bootstrap_ci(per_query["ndcg@10"]),
            "latency_ms": {
                "mean": sum(latencies) / n,
                "p50": percentile(latencies, 50),
                "p95": percentile(latencies, 95),
                "max": max(latencies),
            },
            "routes": dict(routes) or None,
            "_per_query_ndcg": per_query["ndcg@10"],
        }
    return out


def comparisons(results: Dict[str, Any]) -> Dict[str, Any]:
    pairs = [("hybrid", "bm25"), ("hybrid", "dense"), ("hybrid_rerank", "hybrid"), ("adaptive", "hybrid"), ("adaptive", "hybrid_rerank")]
    out = {}
    for a, b in pairs:
        if a in results and b in results:
            d = paired_bootstrap_delta(results[a]["_per_query_ndcg"], results[b]["_per_query_ndcg"])
            d["latency_p50_ratio"] = results[a]["latency_ms"]["p50"] / results[b]["latency_ms"]["p50"]
            out[f"{a} vs {b}"] = d
    return out


def render_markdown(meta: Dict[str, Any], results: Dict[str, Any], comps: Dict[str, Any], k: int) -> str:
    lines = [
        f"# RAGForge benchmark: {meta['dataset']}",
        "",
        f"- Corpus: {meta['n_documents']} documents, {meta['n_queries']} queries (BEIR `{meta['split']}` split)",
        f"- Embedding model: `{meta['embedding_model']}`; reranker: `{meta['reranker_model']}`; devices: {meta['embedding_device']} / {meta['reranker_device']}",
        f"- Retrieval settings: {meta['retrieval_settings']}",
        f"- Hardware: {meta['platform']}, Python {meta['python']}; commit `{meta['git_commit']}`; corpus sha256 `{meta['corpus_sha256'][:16]}…`",
        f"- Latency is wall-clock per query for the full retrieval path (incl. query embedding and reranking), single-threaded, after {meta['warmup_queries']} warm-up queries.",
        "",
        f"| config | nDCG@10 (95% CI) | Recall@{k} | MRR@10 | p50 ms | p95 ms |",
        "|---|---|---|---|---|---|",
    ]
    for name, r in results.items():
        lo, hi = r["ndcg@10_ci95"]
        m, lat = r["metrics"], r["latency_ms"]
        lines.append(f"| {name} | {m['ndcg@10']:.3f} ({lo:.3f}–{hi:.3f}) | {m[f'recall@{k}']:.3f} | {m['mrr@10']:.3f} | {lat['p50']:.1f} | {lat['p95']:.1f} |")
    lines += ["", "## Paired comparisons (nDCG@10, per-query bootstrap)", "", "| comparison | Δ nDCG@10 | 95% CI | significant | p50 latency ratio |", "|---|---|---|---|---|"]
    for name, d in comps.items():
        lines.append(f"| {name} | {d['delta']:+.3f} | {d['ci_low']:+.3f} – {d['ci_high']:+.3f} | {'yes' if d['significant'] else 'no'} | {d['latency_p50_ratio']:.2f}× |")
    adaptive = results.get("adaptive", {}).get("routes")
    if adaptive:
        lines += ["", "## Adaptive routing distribution", ""] + [f"- `{route}`: {count}" for route, count in sorted(adaptive.items(), key=lambda x: -x[1])]
    return "\n".join(lines) + "\n"


async def main_async(args: argparse.Namespace) -> None:
    from app.rag.reranking.cross_encoder import LocalCrossEncoderReranker, resolve_device

    dataset = load_beir(args.dataset_dir, args.split)
    if args.max_queries:
        keep = list(dataset.queries)[: args.max_queries]
        dataset.queries = {q: dataset.queries[q] for q in keep}
        dataset.qrels = {q: dataset.qrels[q] for q in keep}
    print(f"Dataset {dataset.name}: {len(dataset.corpus)} docs, {len(dataset.queries)} queries")

    embedder, reranker = make_embedder(args.embedding_preset), LocalCrossEncoderReranker()
    # Fail fast (before a 10-minute indexing run) if either model can't be loaded.
    embedder.get_dimension()
    reranker._load_model()
    # ignore_cleanup_errors: on Windows ChromaDB keeps its files open until the process exits, so
    # deleting the temp index would otherwise raise PermissionError and lose the finished results.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        engine = Engine(
            dataset, embedder, reranker, Path(tmp), top_k=K, rerank_candidates=args.rerank_candidates,
            bm25_analyzer=args.analyzer, hybrid_fetch_k=args.fetch_k, rrf_bm25_weight=args.bm25_weight, rrf_k=args.rrf_k,
        )
        await engine.build_index()
        results = await evaluate(engine, args.configs, args.warmup, K)

    meta = {
        "dataset": dataset.name, "split": args.split, "n_documents": len(dataset.corpus), "n_queries": len(dataset.queries),
        "embedding_model": embedder.model_name, "reranker_model": reranker.model_name,
        "embedding_device": embedder._device, "reranker_device": resolve_device(reranker.device_setting),
        "rerank_candidates": args.rerank_candidates, "warmup_queries": args.warmup,
        "embedding_preset": args.embedding_preset,
        "retrieval_settings": {"bm25_analyzer": args.analyzer, "hybrid_fetch_k": args.fetch_k, "rrf_bm25_weight": args.bm25_weight, "hybrid_rrf_k": args.rrf_k},
        "corpus_sha256": dataset.corpus_sha256, "git_commit": git_commit(),
        "platform": platform.platform(), "python": platform.python_version(),
        "timestamp": datetime.now(timezone.utc).isoformat(), "index": engine.index_stats,
    }
    comps = comparisons(results)
    for r in results.values():
        r.pop("_per_query_ndcg")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = REPO_ROOT / "bench" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{dataset.name}-{stamp}.json").write_text(json.dumps({"meta": meta, "results": results, "comparisons": comps}, indent=2), encoding="utf-8")
    md = render_markdown(meta, results, comps, K)
    (out_dir / f"{dataset.name}-{stamp}.md").write_text(md, encoding="utf-8")
    print("\n" + md)


def main() -> None:
    # Windows consoles default to cp1252, which cannot print symbols used in the report (e.g. delta).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset-dir", type=Path, required=True, help="BEIR-format directory, e.g. bench/data/scifact")
    p.add_argument("--split", default="test")
    p.add_argument("--configs", nargs="+", default=CONFIGS, choices=CONFIGS)
    p.add_argument("--rerank-candidates", type=int, default=20)
    p.add_argument("--embedding-preset", default="minilm", choices=sorted(EMBEDDING_PRESETS))
    p.add_argument("--analyzer", default=settings.BM25_ANALYZER, choices=ANALYZERS, help="BM25 analyzer (default: app setting)")
    p.add_argument("--fetch-k", type=int, default=settings.HYBRID_FETCH_K, help="candidates per retriever fed to fusion (0 = original max(2*top_k, 10)); default: app setting")
    p.add_argument("--bm25-weight", type=float, default=settings.RRF_BM25_WEIGHT, help="RRF weight of the BM25 list (dense weight is 1); default: app setting")
    p.add_argument("--rrf-k", type=int, default=settings.HYBRID_RRF_K, help="default: app setting")
    p.add_argument("--warmup", type=int, default=5)
    p.add_argument("--max-queries", type=int, default=0, help="debug: evaluate only the first N queries")
    args = p.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
