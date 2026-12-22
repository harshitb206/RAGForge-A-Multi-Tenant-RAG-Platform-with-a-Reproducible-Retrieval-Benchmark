import math

import pytest

from bench.metrics import bootstrap_ci, mrr_at_k, ndcg_at_k, paired_bootstrap_delta, percentile, recall_at_k

QRELS = {"a": 1, "b": 1, "c": 0}
RANKED = ["x", "a", "y", "b"]


def test_recall_at_k():
    assert recall_at_k(RANKED, QRELS, 2) == 0.5
    assert recall_at_k(RANKED, QRELS, 4) == 1.0
    assert recall_at_k(RANKED, {}, 4) == 0.0


def test_mrr_at_k():
    assert mrr_at_k(RANKED, QRELS, 10) == 0.5
    assert mrr_at_k(["x", "y"], QRELS, 10) == 0.0
    assert mrr_at_k(RANKED, QRELS, 1) == 0.0  # first relevant is beyond the cutoff


def test_ndcg_binary_matches_hand_calculation():
    dcg = 1 / math.log2(3) + 1 / math.log2(5)
    idcg = 1 + 1 / math.log2(3)
    assert ndcg_at_k(RANKED, QRELS, 4) == pytest.approx(dcg / idcg)


def test_ndcg_graded_uses_linear_gain():
    qrels = {"a": 2, "b": 1}
    dcg = 1 + 2 / math.log2(3)          # ranked [b, a]
    idcg = 2 + 1 / math.log2(3)
    assert ndcg_at_k(["b", "a"], qrels, 10) == pytest.approx(dcg / idcg)


def test_ndcg_perfect_and_empty():
    assert ndcg_at_k(["a", "b"], QRELS, 10) == pytest.approx(1.0)
    assert ndcg_at_k(["x"], {}, 10) == 0.0


def test_percentile_interpolates_like_numpy():
    assert percentile([1, 2, 3, 4], 50) == 2.5
    assert percentile([1, 2, 3, 4], 95) == pytest.approx(3.85)
    assert percentile([], 50) == 0.0


def test_bootstrap_ci_contains_mean_and_is_deterministic():
    vals = [0.0, 1.0] * 50
    lo, hi = bootstrap_ci(vals)
    assert lo < 0.5 < hi
    assert (lo, hi) == tuple(bootstrap_ci(vals))


def test_paired_delta_detects_consistent_gain_and_null():
    gain = paired_bootstrap_delta([1.0] * 20, [0.0] * 20)
    assert gain["delta"] == 1.0 and gain["significant"]
    null = paired_bootstrap_delta([0.5, 0.7, 0.2, 0.9] * 10, [0.7, 0.5, 0.9, 0.2] * 10)
    assert not null["significant"]
