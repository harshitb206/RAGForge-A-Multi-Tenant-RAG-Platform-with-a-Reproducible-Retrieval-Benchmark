"""Tune hybrid retrieval on a train split and report the result on the held-out test split.

    PYTHONPATH=backend:. python -m bench.sweep --dataset-dir bench/data/scifact

What it does, per embedding preset:
  1. Index the corpus once (dense + BM25 for each analyzer).
  2. Retrieve deep (top-100) dense and BM25 candidate lists once per query.
  3. Score every point of a fusion grid (BM25 analyzer, fusion depth, BM25 weight, RRF k) on the
     TRAIN queries, using the app's own ReciprocalRankFusion on the cached lists.
  4. Pick the variant with the best mean train nDCG@10 (the original behaviour wins ties).
  5. Score the original behaviour and the picked variant on the TEST queries and compare them
     with a paired bootstrap.

Selection never sees the test queries, so the test numbers are an honest estimate of the gain.
Latency is not measured here; use bench.run_benchmark for that.
"""
from __future__ import annotations

import argparse
import asyncio
import itertools
import json
import logging
import platform
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import structlog

structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(logging.WARNING))

from bench.datasets import Dataset, load_beir  # noqa: E402
from bench.metrics import bootstrap_ci, mrr_at_k, ndcg_at_k, paired_bootstrap_delta, recall_at_k  # noqa: E402
from bench.pipelines import Candidates, Engine, HybridVariant, QueryCachingEmbedder  # noqa: E402
from bench.presets import EMBEDDING_PRESETS, env_lines, make_embedder  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
DEPTH = 100  # deepest fusion depth in the grid
BASELINE = HybridVariant()  # the original behaviour: basic analyzer, legacy depth, equal weights, k=60

GRID_ANALYZERS = ("basic", "english")
GRID_FETCH_K = (0, 50, 100)
GRID_BM25_WEIGHT = (0.5, 0.75, 1.0, 1.5, 2.0)
GRID_RRF_K = (10, 30, 60)


def build_grid() -> List[HybridVariant]:
    """Baseline first, so it wins ties and the search can only move away from it on evidence."""
    grid = [
        HybridVariant(analyzer=a, fetch_k=f, bm25_weight=w, rrf_k=k)
        for a, f, w, k in itertools.product(GRID_ANALYZERS, GRID_FETCH_K, GRID_BM25_WEIGHT, GRID_RRF_K)
    ]
    grid.remove(BASELINE)
    return [BASELINE] + grid


def score_ranking(doc_ids: Sequence[str], qrels: Dict[str, int]) -> Tuple[float, float, float]:
    return ndcg_at_k(doc_ids, qrels, 10), recall_at_k(doc_ids, qrels, 10), mrr_at_k(doc_ids, qrels, 10)


def evaluate_variants(
    cands: Dict[str, Candidates], qrels: Dict[str, Dict[str, int]], variants: Sequence[HybridVariant]
) -> Dict[HybridVariant, List[float]]:
    """Per-query nDCG@10 for each variant, in `cands` iteration order."""
    return {
        v: [ndcg_at_k(Engine.fuse_variant(c, v), qrels[qid], 10) for qid, c in cands.items()]
        for v in variants
    }


def select_best(train_scores: Dict[HybridVariant, List[float]]) -> HybridVariant:
    """Highest mean train nDCG@10; dict order breaks ties, so the baseline is kept unless strictly beaten."""
    best, best_mean = None, float("-inf")
    for variant, scores in train_scores.items():
        mean = sum(scores) / len(scores)
        if mean > best_mean + 1e-12:
            best, best_mean = variant, mean
    return best


def summarise(name: str, per_query: Dict[str, Tuple[float, float, float]]) -> Dict[str, Any]:
    n = len(per_query)
    ndcg = [v[0] for v in per_query.values()]
    return {
        "name": name,
        "ndcg@10": sum(ndcg) / n,
        "ndcg@10_ci95": bootstrap_ci(ndcg),
        "recall@10": sum(v[1] for v in per_query.values()) / n,
        "mrr@10": sum(v[2] for v in per_query.values()) / n,
        "_per_query_ndcg": ndcg,
    }


async def collect(engine: Engine, queries: Dict[str, str], analyzers: Sequence[str], label: str) -> Dict[str, Candidates]:
    out: Dict[str, Candidates] = {}
    for i, (qid, text) in enumerate(queries.items(), start=1):
        out[qid] = await engine.collect_candidates(text, DEPTH, analyzers)
        if i % 50 == 0 or i == len(queries):
            print(f"  retrieved {label} candidates: {i}/{len(queries)}", end="\r", flush=True)
    print()
    return out


def subset(ds: Dataset, limit: int) -> Dataset:
    if not limit:
        return ds
    keep = list(ds.queries)[:limit]
    return Dataset(ds.name, ds.corpus, {q: ds.queries[q] for q in keep}, {q: ds.qrels[q] for q in keep}, ds.corpus_sha256)


async def run_preset(preset: str, train: Dataset, test: Dataset, grid: List[HybridVariant]) -> Dict[str, Any]:
    print(f"\n=== embedding preset: {preset} ({EMBEDDING_PRESETS[preset]['model_name']}) ===")
    embedder = QueryCachingEmbedder(make_embedder(preset))
    embedder.get_dimension()  # fail fast if the model cannot be loaded
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        engine = Engine(test, embedder, reranker=None, workdir=Path(tmp), top_k=10)
        await engine.build_index()
        analyzers = sorted({v.analyzer for v in grid})
        for a in analyzers:
            engine.ensure_bm25(a)

        train_c = await collect(engine, train.queries, analyzers, "train")
        test_c = await collect(engine, test.queries, analyzers, "test")

    print(f"Scoring {len(grid)} variants on {len(train_c)} train queries ...")
    train_scores = evaluate_variants(train_c, train.qrels, grid)
    best = select_best(train_scores)
    ranked = sorted(grid, key=lambda v: -sum(train_scores[v]) / len(train_scores[v]))

    def on_test(variant: HybridVariant) -> Dict[str, Tuple[float, float, float]]:
        return {qid: score_ranking(Engine.fuse_variant(c, variant), test.qrels[qid]) for qid, c in test_c.items()}

    rows = {
        "hybrid (original settings)": summarise("hybrid (original settings)", on_test(BASELINE)),
        "hybrid (tuned on train)": summarise("hybrid (tuned on train)", on_test(best)),
        "dense only": summarise("dense only", {
            qid: score_ranking([c.document_name for c in cands.dense[:10]], test.qrels[qid]) for qid, cands in test_c.items()
        }),
        "bm25 (basic analyzer)": summarise("bm25 (basic analyzer)", {
            qid: score_ranking([c.document_name for c in cands.bm25["basic"][:10]], test.qrels[qid]) for qid, cands in test_c.items()
        }),
        "bm25 (english analyzer)": summarise("bm25 (english analyzer)", {
            qid: score_ranking([c.document_name for c in cands.bm25["english"][:10]], test.qrels[qid]) for qid, cands in test_c.items()
        }),
    }
    tuned_vs_base = paired_bootstrap_delta(rows["hybrid (tuned on train)"]["_per_query_ndcg"], rows["hybrid (original settings)"]["_per_query_ndcg"])
    return {
        "preset": preset,
        "model": EMBEDDING_PRESETS[preset]["model_name"],
        "best_variant": best,
        "best_variant_label": best.label,
        "train_top5": [
            {"variant": v.label, "train_ndcg@10": sum(train_scores[v]) / len(train_scores[v])} for v in ranked[:5]
        ],
        "train_baseline_ndcg@10": sum(train_scores[BASELINE]) / len(train_scores[BASELINE]),
        "train_best_ndcg@10": sum(train_scores[best]) / len(train_scores[best]),
        "test_rows": rows,
        "tuned_vs_original_test": tuned_vs_base,
        "n_train": len(train_c),
        "n_test": len(test_c),
        "index": engine.index_stats,
    }


def render_markdown(meta: Dict[str, Any], runs: List[Dict[str, Any]], cross: List[Dict[str, Any]]) -> str:
    L = [
        f"# RAGForge tuning sweep: {meta['dataset']}",
        "",
        f"- Tuned on {runs[0]['n_train']} train queries, reported on {runs[0]['n_test']} held-out test queries. Corpus: {meta['n_documents']} documents.",
        f"- Grid: {len(meta['grid'])} variants (analyzer × fusion depth × BM25 weight × RRF k). The original settings are variant 1 and win ties.",
        f"- Hardware: {meta['platform']}, Python {meta['python']}; corpus sha256 `{meta['corpus_sha256'][:16]}…`",
        "- Test numbers use settings chosen without looking at the test queries.",
        "",
    ]
    for r in runs:
        L += [f"## {r['preset']} (`{r['model']}`)", "", "| system (test split) | nDCG@10 (95% CI) | Recall@10 | MRR@10 |", "|---|---|---|---|"]
        for row in r["test_rows"].values():
            lo, hi = row["ndcg@10_ci95"]
            L.append(f"| {row['name']} | {row['ndcg@10']:.3f} ({lo:.3f}–{hi:.3f}) | {row['recall@10']:.3f} | {row['mrr@10']:.3f} |")
        d = r["tuned_vs_original_test"]
        L += [
            "",
            f"Selected on train: `{r['best_variant_label']}` (train nDCG@10 {r['train_baseline_ndcg@10']:.3f} → {r['train_best_ndcg@10']:.3f}).",
            f"Tuned vs original on test: Δ nDCG@10 {d['delta']:+.3f} (95% CI {d['ci_low']:+.3f} to {d['ci_high']:+.3f}), "
            f"{'significant' if d['significant'] else 'not significant'}.",
            "",
            "Top 5 variants on train:",
            "",
        ] + [f"{i}. {t['variant']}: {t['train_ndcg@10']:.3f}" for i, t in enumerate(r["train_top5"], start=1)] + [""]
    if len(cross) > 1:
        L += ["## Across embedding models (test split, paired vs first row)", "", "| system | nDCG@10 | Δ vs first row | 95% CI | significant |", "|---|---|---|---|---|"]
        for row in cross:
            d = row.get("delta")
            delta = "—" if d is None else f"{d['delta']:+.3f}"
            ci = "—" if d is None else f"{d['ci_low']:+.3f} to {d['ci_high']:+.3f}"
            sig = "—" if d is None else ("yes" if d["significant"] else "no")
            L.append(f"| {row['name']} | {row['ndcg@10']:.3f} | {delta} | {ci} | {sig} |")
        L.append("")
    best = max(runs, key=lambda r: r["test_rows"]["hybrid (tuned on train)"]["ndcg@10"])
    L += ["## .env lines for the best tuned configuration", "", "```"] + env_lines(best["preset"])
    v: HybridVariant = best["best_variant"]
    L += [f"BM25_ANALYZER={v.analyzer}", f"HYBRID_FETCH_K={v.fetch_k}", f"RRF_BM25_WEIGHT={v.bm25_weight:g}", f"HYBRID_RRF_K={v.rrf_k}", "RETRIEVAL_STRATEGY=hybrid", "```", ""]
    L += ["Re-index every collection after changing the embedding model: vectors from different models are not comparable.", ""]
    return "\n".join(L)


async def main_async(args: argparse.Namespace) -> None:
    train = subset(load_beir(args.dataset_dir, "train"), args.max_train_queries)
    test = subset(load_beir(args.dataset_dir, "test"), args.max_test_queries)
    overlap = set(train.queries) & set(test.queries)
    if overlap:
        raise SystemExit(f"{len(overlap)} query ids appear in both train and test; refusing to tune on test data.")
    print(f"Dataset {test.name}: {len(test.corpus)} docs; {len(train.queries)} train / {len(test.queries)} test queries")

    grid = build_grid()
    runs = [await run_preset(p, train, test, grid) for p in args.embedding_presets]

    cross: List[Dict[str, Any]] = []
    ref = runs[0]["test_rows"]["hybrid (original settings)"]["_per_query_ndcg"]
    for r in runs:
        for key in ("hybrid (original settings)", "hybrid (tuned on train)"):
            row = r["test_rows"][key]
            delta = None if (r is runs[0] and key == "hybrid (original settings)") else paired_bootstrap_delta(row["_per_query_ndcg"], ref)
            cross.append({"name": f"{r['preset']} · {key}", "ndcg@10": row["ndcg@10"], "delta": delta})

    meta = {
        "dataset": test.name, "n_documents": len(test.corpus), "corpus_sha256": test.corpus_sha256,
        "platform": platform.platform(), "python": platform.python_version(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "grid": [v.label for v in grid],
    }
    md = render_markdown(meta, runs, cross)
    for r in runs:
        r["best_variant"] = r["best_variant"].__dict__
        for row in r["test_rows"].values():
            row.pop("_per_query_ndcg")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = REPO_ROOT / "bench" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"sweep-{test.name}-{stamp}.json").write_text(json.dumps({"meta": meta, "runs": runs}, indent=2, default=str), encoding="utf-8")
    (out_dir / f"sweep-{test.name}-{stamp}.md").write_text(md, encoding="utf-8")
    print("\n" + md)


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset-dir", type=Path, required=True)
    p.add_argument("--embedding-presets", nargs="+", default=["minilm"], choices=sorted(EMBEDDING_PRESETS))
    p.add_argument("--max-train-queries", type=int, default=0, help="debug: tune on only the first N train queries")
    p.add_argument("--max-test-queries", type=int, default=0, help="debug: evaluate only the first N test queries")
    asyncio.run(main_async(p.parse_args()))


if __name__ == "__main__":
    main()
