"""Tests for the tuning knobs: analyzers, weighted RRF, fusion depth, and the sweep's fidelity to the app."""
import asyncio

import pytest

from app.rag.retrieval import bm25 as bm25_module
from app.rag.retrieval.bm25 import BM25Retriever, invalidate_bm25_cache
from app.rag.retrieval.fusion import ReciprocalRankFusion
from app.rag.retrieval.hybrid import HybridRetriever
from app.rag.retrieval.text_analysis import analyze
from app.rag.retrieval.types import RetrievedChunk
from bench import sweep
from bench.datasets import Dataset
from bench.pipelines import WORKSPACE_ID, Engine, HybridVariant
from bench.tests.test_pipeline_smoke import HashEmbedder, OverlapReranker


def chunk(cid, rank_hint=0):
    return RetrievedChunk(chunk_id=cid, document_id=cid, document_name=cid, content=cid, page_number=1, chunk_index=0, score=1.0)


# ---------------------------------------------------------------- analyzers
def test_basic_analyzer_matches_original_tokenizer():
    assert analyze("Regulation, of the T-cells!", "basic") == ["regulation", "of", "the", "t", "cells"]


def test_english_analyzer_drops_stopwords_and_stems():
    assert analyze("The regulation of proteins regulated cells", "english") == ["regul", "protein", "regul", "cell"]


def test_unknown_analyzer_is_rejected():
    with pytest.raises(ValueError):
        analyze("x", "klingon")


def test_stemming_lets_inflected_forms_match():
    # exact-token BM25 cannot connect "inhibits" to "inhibition"; the english analyzer can
    assert set(analyze("inhibits", "english")) & set(analyze("inhibition of growth", "english"))
    assert not set(analyze("inhibits", "basic")) & set(analyze("inhibition of growth", "basic"))


def test_bm25_cache_key_is_backwards_compatible_and_analyzer_specific():
    assert BM25Retriever("basic").cache_key(WORKSPACE_ID) == str(WORKSPACE_ID)
    assert BM25Retriever("english").cache_key(WORKSPACE_ID) == f"{WORKSPACE_ID}:english"


def test_invalidate_clears_every_analyzer_for_a_workspace():
    other = "11111111-1111-1111-1111-111111111111"
    bm25_module._BM25_INDEX_CACHE.update({str(WORKSPACE_ID): 1, f"{WORKSPACE_ID}:english": 2, other: 3})
    invalidate_bm25_cache(WORKSPACE_ID)
    assert list(bm25_module._BM25_INDEX_CACHE) == [other]
    bm25_module._BM25_INDEX_CACHE.clear()


# ---------------------------------------------------------------- weighted RRF
def test_default_weights_are_plain_rrf():
    fused = ReciprocalRankFusion(k=60).fuse([chunk("a"), chunk("b")], [chunk("b"), chunk("a")], top_k=2)
    assert [c.rrf_score for c in fused] == pytest.approx([1 / 61 + 1 / 62] * 2, abs=1e-5)  # symmetric lists tie exactly


def test_bm25_weight_breaks_a_tie_toward_bm25():
    dense, bm25 = [chunk("a"), chunk("b")], [chunk("b"), chunk("a")]
    assert ReciprocalRankFusion(k=60, bm25_weight=3.0).fuse(dense, bm25, top_k=2)[0].chunk_id == "b"
    assert ReciprocalRankFusion(k=60, dense_weight=3.0).fuse(dense, bm25, top_k=2)[0].chunk_id == "a"


def test_rrf_scores_match_hand_computation():
    fused = ReciprocalRankFusion(k=10, bm25_weight=2.0).fuse([chunk("a")], [chunk("a")], top_k=1)
    assert fused[0].rrf_score == pytest.approx(1 / 11 + 2 / 11, abs=1e-5)


# ---------------------------------------------------------------- fusion depth
def test_fetch_depth():
    assert HybridRetriever.fetch_depth(10, 0) == 20  # original behaviour
    assert HybridRetriever.fetch_depth(10, 50) == 50
    assert HybridRetriever.fetch_depth(10, 3) == 10  # never below top_k


# ---------------------------------------------------------------- sweep fidelity
CORPUS = {f"d{i}": text for i, text in enumerate([
    "regulation of protein expression in cancer cells",
    "inhibition of tumour growth by small molecules",
    "gene regulation and transcription factors",
    "protein folding and chaperone activity",
    "tumour suppressor pathways inhibit cell division",
    "cell membrane transport proteins",
    "regulated expression of oncogenes",
    "growth factor signalling in development",
    "chaperones assist protein folding",
    "metabolic regulation in liver cells",
    "inhibitors of kinase activity",
    "dna repair pathways in cancer",
])}
QUERIES = {"q1": "regulation of protein expression", "q2": "inhibits tumour growth", "q3": "protein folding chaperones"}
QRELS = {"q1": {"d0": 1, "d6": 1}, "q2": {"d1": 1, "d4": 1}, "q3": {"d3": 1, "d8": 1}}


@pytest.fixture
def engine(tmp_path):
    ds = Dataset("tune-smoke", CORPUS, QUERIES, QRELS, "0" * 64)
    eng = Engine(ds, HashEmbedder(), OverlapReranker(), tmp_path, top_k=10)
    asyncio.run(eng.build_index())
    eng.ensure_bm25("english")
    yield eng
    bm25_module._BM25_INDEX_CACHE.clear()


@pytest.mark.parametrize("variant", [
    HybridVariant(),
    HybridVariant(analyzer="english", fetch_k=50, bm25_weight=1.5, rrf_k=30),
    HybridVariant(analyzer="english", fetch_k=0, bm25_weight=0.5, rrf_k=10),
    HybridVariant(analyzer="basic", fetch_k=100, bm25_weight=2.0, rrf_k=60),
])
def test_fuse_variant_equals_production_hybrid_retriever(engine, variant):
    """The sweep reuses deep candidate lists; its rankings must equal what HybridRetriever returns live."""
    live = HybridRetriever(
        dense_retriever=engine.dense,
        bm25_retriever=engine.ensure_bm25(variant.analyzer),
        rrf_fusion=ReciprocalRankFusion(k=variant.rrf_k, dense_weight=variant.dense_weight, bm25_weight=variant.bm25_weight),
        fetch_k=variant.fetch_k,
    )
    for text in QUERIES.values():
        expected = [c.document_name for c in asyncio.run(live.retrieve(WORKSPACE_ID, text, top_k=10))]
        cands = asyncio.run(engine.collect_candidates(text, sweep.DEPTH, ["basic", "english"]))
        assert Engine.fuse_variant(cands, variant) == expected


def test_grid_starts_with_baseline_and_has_no_duplicates():
    grid = sweep.build_grid()
    assert grid[0] == sweep.BASELINE
    assert len(grid) == len(set(grid)) == len(sweep.GRID_ANALYZERS) * len(sweep.GRID_FETCH_K) * len(sweep.GRID_BM25_WEIGHT) * len(sweep.GRID_RRF_K)


def test_select_best_keeps_baseline_on_ties_and_picks_strict_improvements():
    base, other = sweep.BASELINE, HybridVariant(analyzer="english")
    assert sweep.select_best({base: [0.5, 0.5], other: [0.5, 0.5]}) == base
    assert sweep.select_best({base: [0.5, 0.5], other: [0.6, 0.5]}) == other


def test_end_to_end_sweep_pipeline_on_toy_data(engine):
    grid = sweep.build_grid()
    cands = {qid: asyncio.run(engine.collect_candidates(t, sweep.DEPTH, ["basic", "english"])) for qid, t in QUERIES.items()}
    scores = sweep.evaluate_variants(cands, QRELS, grid)
    assert set(scores) == set(grid) and all(len(v) == len(QUERIES) for v in scores.values())
    assert sweep.select_best(scores) in grid
    assert all(0.0 <= s <= 1.0 for v in scores.values() for s in v)


def test_sweep_cli_flow_end_to_end(tmp_path, monkeypatch):
    """Full main_async on a synthetic BEIR directory: train/test split, selection, report and JSON files."""
    import argparse, json

    d = tmp_path / "toy"
    (d / "qrels").mkdir(parents=True)
    (d / "corpus.jsonl").write_text("\n".join(json.dumps({"_id": k, "title": "", "text": v}) for k, v in CORPUS.items()), encoding="utf-8")
    queries = {**{f"tr{i}": t for i, t in enumerate(QUERIES.values())}, **{f"te{i}": t for i, t in enumerate(QUERIES.values())}}
    (d / "queries.jsonl").write_text("\n".join(json.dumps({"_id": k, "text": v}) for k, v in queries.items()), encoding="utf-8")
    for split, prefix in (("train", "tr"), ("test", "te")):
        rows = ["query-id\tcorpus-id\tscore"] + [f"{prefix}{i}\t{doc}\t1" for i, rel in enumerate(QRELS.values()) for doc in rel]
        (d / "qrels" / f"{split}.tsv").write_text("\n".join(rows), encoding="utf-8")

    monkeypatch.setattr(sweep, "make_embedder", lambda preset: HashEmbedder())
    monkeypatch.setitem(sweep.EMBEDDING_PRESETS, "minilm", {"model_name": "hash-double"})
    monkeypatch.setattr(sweep, "REPO_ROOT", tmp_path)
    args = argparse.Namespace(dataset_dir=d, embedding_presets=["minilm"], max_train_queries=0, max_test_queries=0)
    asyncio.run(sweep.main_async(args))

    out = list((tmp_path / "bench" / "results").glob("sweep-toy-*"))
    assert {f.suffix for f in out} == {".json", ".md"}
    data = json.loads(next(f for f in out if f.suffix == ".json").read_text(encoding="utf-8"))
    run = data["runs"][0]
    assert run["n_train"] == run["n_test"] == 3
    assert run["train_best_ndcg@10"] >= run["train_baseline_ndcg@10"]  # selection can never be worse than baseline on train
    md = next(f for f in out if f.suffix == ".md").read_text(encoding="utf-8")
    assert "hybrid (tuned on train)" in md and "BM25_ANALYZER=" in md


def test_sweep_refuses_overlapping_train_and_test(tmp_path, monkeypatch):
    import argparse, json

    d = tmp_path / "leaky"
    (d / "qrels").mkdir(parents=True)
    (d / "corpus.jsonl").write_text(json.dumps({"_id": "d0", "title": "", "text": "x y"}), encoding="utf-8")
    (d / "queries.jsonl").write_text(json.dumps({"_id": "q", "text": "x"}), encoding="utf-8")
    for split in ("train", "test"):
        (d / "qrels" / f"{split}.tsv").write_text("query-id\tcorpus-id\tscore\nq\td0\t1", encoding="utf-8")
    with pytest.raises(SystemExit, match="refusing to tune on test"):
        asyncio.run(sweep.main_async(argparse.Namespace(dataset_dir=d, embedding_presets=["minilm"], max_train_queries=0, max_test_queries=0)))


def test_hybrid_retriever_wires_app_settings_into_its_default_fusion():
    from app.core.config import settings

    hybrid = HybridRetriever(dense_retriever=object(), bm25_retriever=object())
    assert (hybrid.rrf_fusion.k, hybrid.rrf_fusion.bm25_weight, hybrid.rrf_fusion.dense_weight, hybrid.fetch_k) == (
        settings.HYBRID_RRF_K, settings.RRF_BM25_WEIGHT, settings.RRF_DENSE_WEIGHT, settings.HYBRID_FETCH_K,
    )
    assert ReciprocalRankFusion().bm25_weight == 1.0  # the generic fusion class stays plain RRF
