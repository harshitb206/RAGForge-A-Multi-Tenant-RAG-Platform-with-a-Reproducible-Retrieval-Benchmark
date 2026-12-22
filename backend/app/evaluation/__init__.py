"""RAGForge Evaluation Lab Subsystem."""

from app.evaluation.types import (
    PRESET_CONFIGURATIONS,
    EvaluationRunConfig,
    EvaluationSummaryMetrics,
)
from app.evaluation.fingerprint import compute_reproducibility_fingerprint
from app.evaluation.retrieval_metrics import calculate_retrieval_metrics
from app.evaluation.generation_metrics import calculate_generation_metrics
from app.evaluation.latency import compute_latency_stats, StageTimer
from app.evaluation.runner import EvaluationRunner
from app.evaluation.dataset_service import DatasetService

__all__ = [
    "PRESET_CONFIGURATIONS",
    "EvaluationRunConfig",
    "EvaluationSummaryMetrics",
    "compute_reproducibility_fingerprint",
    "calculate_retrieval_metrics",
    "calculate_generation_metrics",
    "compute_latency_stats",
    "StageTimer",
    "EvaluationRunner",
    "DatasetService",
]
