import math
import time
from typing import Dict, List, Optional


class StageTimer:
    """Monotonic timer context manager measuring stage elapsed time in milliseconds."""

    def __init__(self):
        self._start_time: Optional[float] = None
        self._elapsed_ms: float = 0.0

    def __enter__(self):
        self._start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._start_time is not None:
            self._elapsed_ms = (time.perf_counter() - self._start_time) * 1000.0

    @property
    def elapsed_ms(self) -> float:
        return round(self._elapsed_ms, 2)


def compute_latency_stats(values: List[float]) -> Dict[str, float]:
    """Calculates aggregate statistics over a list of numeric values (e.g. latencies)."""
    valid_values = [v for v in values if v is not None and not math.isnan(v)]
    count = len(valid_values)
    if count == 0:
        return {
            "count": 0,
            "mean": 0.0,
            "median": 0.0,
            "p95": 0.0,
            "min": 0.0,
            "max": 0.0,
            "stddev": 0.0,
        }

    sorted_vals = sorted(valid_values)
    mean_val = sum(sorted_vals) / count

    # Median
    if count % 2 == 1:
        median_val = sorted_vals[count // 2]
    else:
        median_val = (sorted_vals[(count // 2) - 1] + sorted_vals[count // 2]) / 2.0

    # P95
    p95_idx = int(math.ceil(0.95 * count)) - 1
    p95_idx = max(0, min(p95_idx, count - 1))
    p95_val = sorted_vals[p95_idx]

    # Standard deviation
    variance = sum((x - mean_val) ** 2 for x in sorted_vals) / count
    stddev_val = math.sqrt(variance)

    return {
        "count": count,
        "mean": round(mean_val, 2),
        "median": round(median_val, 2),
        "p95": round(p95_val, 2),
        "min": round(sorted_vals[0], 2),
        "max": round(sorted_vals[-1], 2),
        "stddev": round(stddev_val, 2),
    }
