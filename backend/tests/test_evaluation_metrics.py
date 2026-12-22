import pytest
from app.evaluation.fingerprint import compute_reproducibility_fingerprint
from app.evaluation.generation_metrics import calculate_faithfulness_metrics, calculate_generation_metrics
from app.evaluation.latency import compute_latency_stats
from app.evaluation.retrieval_metrics import calculate_retrieval_metrics, evaluate_chunk_relevance


def test_retrieval_metrics_calculation():
    retrieved = [
        {"id": "c1", "document_id": "d1", "content": "BM25 retrieval info"},
        {"id": "c2", "document_id": "d1", "content": "Dense embeddings info"},
        {"id": "c3", "document_id": "d2", "content": "Reranking cross encoder"},
    ]
    gt_chunks = ["c2", "c4"]

    # Test chunk_id matching
    res = calculate_retrieval_metrics(
        retrieved_chunks=retrieved,
        ground_truth_chunk_ids=gt_chunks,
        ground_truth_document_ids=[],
        ground_truth_text_snippets=[],
    )
    assert res["matching_method"] == "chunk_id"
    assert res["first_relevant_rank"] == 2
    assert res["mrr"] == 0.5
    assert res["precision"]["p@1"] == 0.0
    assert res["precision"]["p@3"] == 0.3333
    assert res["recall"]["r@3"] == 0.5
    assert "ndcg@5" in res["ndcg"]


def test_retrieval_metrics_document_fallback():
    retrieved = [
        {"id": "c1", "document_id": "d1", "content": "Content A"},
        {"id": "c2", "document_id": "d2", "content": "Content B"},
    ]
    res = calculate_retrieval_metrics(
        retrieved_chunks=retrieved,
        ground_truth_chunk_ids=[],
        ground_truth_document_ids=["d1"],
        ground_truth_text_snippets=[],
    )
    assert res["matching_method"] == "document_id"
    assert res["first_relevant_rank"] == 1
    assert res["mrr"] == 1.0
    assert res["precision"]["p@1"] == 1.0


def test_faithfulness_metrics():
    ver_result = {
        "verification_enabled": True,
        "supported_claim_count": 3,
        "partially_supported_claim_count": 1,
        "unsupported_claim_count": 0,
        "verification_verified": True,
        "verification_confidence": 0.9,
    }
    fm = calculate_faithfulness_metrics(ver_result)
    assert fm["evaluated"] is True
    assert fm["faithfulness"] == 0.875
    assert fm["total_claims"] == 4
    assert fm["zero_claims_edge_case"] is False


def test_zero_claims_edge_case():
    ver_result = {
        "verification_enabled": True,
        "supported_claim_count": 0,
        "partially_supported_claim_count": 0,
        "unsupported_claim_count": 0,
    }
    fm = calculate_faithfulness_metrics(ver_result)
    assert fm["zero_claims_edge_case"] is True
    assert fm["faithfulness"] == 1.0


def test_latency_stats():
    vals = [10.0, 20.0, 30.0, 40.0, 50.0, 100.0]
    stats = compute_latency_stats(vals)
    assert stats["count"] == 6
    assert stats["min"] == 10.0
    assert stats["max"] == 100.0
    assert stats["median"] == 35.0
    assert stats["mean"] == 41.67
    assert stats["p95"] == 100.0


def test_reproducibility_fingerprint():
    fp1 = compute_reproducibility_fingerprint(
        dataset_id="ds1",
        dataset_version=1,
        question_ids=["q1", "q2"],
        config_snapshot={"strategy": "hybrid"},
        models_snapshot={"llm": "gemini"},
    )
    fp2 = compute_reproducibility_fingerprint(
        dataset_id="ds1",
        dataset_version=1,
        question_ids=["q2", "q1"],
        config_snapshot={"strategy": "hybrid"},
        models_snapshot={"llm": "gemini"},
    )
    assert fp1 == fp2
    assert len(fp1) == 64
