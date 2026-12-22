"""Standard IR metrics, implemented independently of the app so they can cross-check it.

Conventions follow BEIR / pytrec_eval so numbers are comparable with published results:
linear gain, log2(rank + 1) discount, binary or graded qrels, queries with no relevant
documents are excluded upstream.
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Sequence


def recall_at_k(ranked: Sequence[str], qrels: Dict[str, int], k: int) -> float:
    relevant = {d for d, g in qrels.items() if g > 0}
    if not relevant:
        return 0.0
    return len(relevant.intersection(ranked[:k])) / len(relevant)


def mrr_at_k(ranked: Sequence[str], qrels: Dict[str, int], k: int) -> float:
    for rank, doc in enumerate(ranked[:k], start=1):
        if qrels.get(doc, 0) > 0:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(ranked: Sequence[str], qrels: Dict[str, int], k: int) -> float:
    dcg = sum(
        qrels.get(doc, 0) / math.log2(rank + 1)
        for rank, doc in enumerate(ranked[:k], start=1)
        if qrels.get(doc, 0) > 0
    )
    ideal = sorted((g for g in qrels.values() if g > 0), reverse=True)[:k]
    idcg = sum(g / math.log2(rank + 1) for rank, g in enumerate(ideal, start=1))
    return dcg / idcg if idcg > 0 else 0.0


def percentile(values: Sequence[float], pct: float) -> float:
    """Linear-interpolated percentile (same definition as numpy's default)."""
    if not values:
        return 0.0
    xs = sorted(values)
    pos = (len(xs) - 1) * pct / 100.0
    lo, hi = math.floor(pos), math.ceil(pos)
    if lo == hi:
        return xs[int(pos)]
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def bootstrap_ci(values: Sequence[float], n_resamples: int = 2000, seed: int = 42) -> List[float]:
    """95% percentile-bootstrap confidence interval of the mean."""
    if not values:
        return [0.0, 0.0]
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_resamples))
    return [means[int(0.025 * n_resamples)], means[int(0.975 * n_resamples) - 1]]


def paired_bootstrap_delta(a: Sequence[float], b: Sequence[float], n_resamples: int = 2000, seed: int = 42) -> Dict[str, float]:
    """Mean(a - b) with a 95% paired-bootstrap CI. `a` and `b` are per-query scores in the same order."""
    assert len(a) == len(b), "paired samples must have equal length"
    diffs = [x - y for x, y in zip(a, b)]
    lo, hi = bootstrap_ci(diffs, n_resamples, seed)
    mean = sum(diffs) / len(diffs) if diffs else 0.0
    return {"delta": mean, "ci_low": lo, "ci_high": hi, "significant": bool(lo > 0 or hi < 0)}
