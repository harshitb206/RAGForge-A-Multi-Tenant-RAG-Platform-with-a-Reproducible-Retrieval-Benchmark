from app.core.config import settings
from app.rag.adaptive.types import QueryAnalysis, QueryType, RetrievalPlan


class AdaptivePolicy:
    """
    Maps QueryAnalysis to a concrete RetrievalPlan based on configured rules,
    strategy mappings, top-k candidate sizes, and fallback thresholds.
    """

    def __init__(self, confidence_threshold: float = None):
        self.confidence_threshold = (
            confidence_threshold
            if confidence_threshold is not None
            else settings.ADAPTIVE_CONFIDENCE_THRESHOLD
        )

    def create_plan(self, analysis: QueryAnalysis) -> RetrievalPlan:
        # Fallback check if confidence is below threshold
        if analysis.confidence < self.confidence_threshold:
            return RetrievalPlan(
                strategy=settings.ADAPTIVE_DEFAULT_STRATEGY,
                candidate_top_k=settings.ADAPTIVE_HYBRID_TOP_K,
                final_top_k=settings.RAG_DEFAULT_TOP_K,
                reranking_enabled=settings.ADAPTIVE_DEFAULT_RERANKING_ENABLED,
                reason=f"Low confidence ({analysis.confidence:.2f} < {self.confidence_threshold:.2f}). Falling back to default '{settings.ADAPTIVE_DEFAULT_STRATEGY}' strategy.",
                confidence=analysis.confidence,
                query_type=analysis.query_type
            )

        if analysis.query_type == QueryType.KEYWORD:
            return RetrievalPlan(
                strategy=settings.ADAPTIVE_KEYWORD_STRATEGY,
                candidate_top_k=settings.ADAPTIVE_KEYWORD_TOP_K,
                final_top_k=settings.RAG_DEFAULT_TOP_K,
                reranking_enabled=False,
                reason="Keyword-heavy query detected; using BM25 lexical search for exact token matching.",
                confidence=analysis.confidence,
                query_type=QueryType.KEYWORD
            )

        elif analysis.query_type == QueryType.SEMANTIC:
            return RetrievalPlan(
                strategy=settings.ADAPTIVE_SEMANTIC_STRATEGY,
                candidate_top_k=settings.ADAPTIVE_SEMANTIC_TOP_K,
                final_top_k=settings.RAG_DEFAULT_TOP_K,
                reranking_enabled=False,
                reason="Semantic/conceptual query detected; using Dense vector retrieval for semantic similarity.",
                confidence=analysis.confidence,
                query_type=QueryType.SEMANTIC
            )

        elif analysis.query_type == QueryType.HYBRID:
            return RetrievalPlan(
                strategy=settings.ADAPTIVE_HYBRID_STRATEGY,
                candidate_top_k=settings.ADAPTIVE_HYBRID_TOP_K,
                final_top_k=settings.RAG_DEFAULT_TOP_K,
                reranking_enabled=True,
                reason="Hybrid query with technical terms and semantic context detected; combining BM25 + Dense via RRF Fusion with Cross-Encoder reranking.",
                confidence=analysis.confidence,
                query_type=QueryType.HYBRID
            )

        else:  # AMBIGUOUS
            return RetrievalPlan(
                strategy=settings.ADAPTIVE_AMBIGUOUS_STRATEGY,
                candidate_top_k=settings.ADAPTIVE_AMBIGUOUS_TOP_K,
                final_top_k=settings.RAG_DEFAULT_TOP_K,
                reranking_enabled=True,
                reason="Ambiguous/short query detected; expanding candidate search pool to 20 candidates with Cross-Encoder reranking to capture contextual relevance.",
                confidence=analysis.confidence,
                query_type=QueryType.AMBIGUOUS
            )
