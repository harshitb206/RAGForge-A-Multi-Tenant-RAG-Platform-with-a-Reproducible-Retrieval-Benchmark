import time
from typing import Tuple
from app.rag.adaptive.analyzer import QueryAnalyzer
from app.rag.adaptive.policy import AdaptivePolicy
from app.rag.adaptive.types import QueryAnalysis, RetrievalPlan, AdaptiveMetadata


class AdaptiveRouter:
    """
    Adaptive RAG Router that orchestrates query analysis, policy evaluation,
    and latency measurement.
    """

    def __init__(self, analyzer: QueryAnalyzer = None, policy: AdaptivePolicy = None):
        self.analyzer = analyzer or QueryAnalyzer()
        self.policy = policy or AdaptivePolicy()

    def route(self, query: str) -> Tuple[RetrievalPlan, QueryAnalysis, float]:
        start_time = time.perf_counter()
        analysis = self.analyzer.analyze(query)
        plan = self.policy.create_plan(analysis)
        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        return plan, analysis, elapsed_ms

    def build_metadata(
        self, plan: RetrievalPlan, analysis: QueryAnalysis
    ) -> AdaptiveMetadata:
        return AdaptiveMetadata(
            query_type=plan.query_type.value,
            confidence=plan.confidence,
            selected_strategy=plan.strategy,
            reason=plan.reason,
            candidate_top_k=plan.candidate_top_k,
            final_top_k=plan.final_top_k,
            signals=analysis.signals
        )
