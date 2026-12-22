import pytest
from app.rag.adaptive.analyzer import QueryAnalyzer
from app.rag.adaptive.policy import AdaptivePolicy
from app.rag.adaptive.router import AdaptiveRouter
from app.rag.adaptive.types import QueryAnalysis, QueryType


def test_adaptive_policy_mapping():
    policy = AdaptivePolicy(confidence_threshold=0.60)

    # Keyword analysis -> BM25 plan
    kw_analysis = QueryAnalysis(
        query="BM25Okapi parameters",
        query_type=QueryType.KEYWORD,
        token_count=2,
        keyword_score=0.8,
        semantic_score=0.1,
        ambiguity_score=0.0,
        confidence=0.8,
        signals=["technical_term:BM25Okapi"]
    )
    plan_kw = policy.create_plan(kw_analysis)
    assert plan_kw.strategy == "bm25"
    assert plan_kw.reranking_enabled is False

    # Ambiguous analysis -> Hybrid + Reranking + Expanded candidate pool
    amb_analysis = QueryAnalysis(
        query="How does it work?",
        query_type=QueryType.AMBIGUOUS,
        token_count=4,
        keyword_score=0.0,
        semantic_score=0.4,
        ambiguity_score=0.8,
        confidence=0.75,
        signals=["ambiguous_pronoun:it"]
    )
    plan_amb = policy.create_plan(amb_analysis)
    assert plan_amb.strategy == "hybrid"
    assert plan_amb.reranking_enabled is True
    assert plan_amb.candidate_top_k == 20


def test_adaptive_policy_low_confidence_fallback():
    policy = AdaptivePolicy(confidence_threshold=0.80)
    low_conf_analysis = QueryAnalysis(
        query="some vague question",
        query_type=QueryType.SEMANTIC,
        token_count=3,
        keyword_score=0.2,
        semantic_score=0.5,
        ambiguity_score=0.2,
        confidence=0.55,
        signals=[]
    )
    plan = policy.create_plan(low_conf_analysis)
    assert "Low confidence" in plan.reason
    assert plan.strategy == "dense"  # default strategy


def test_adaptive_router_performance_and_metadata():
    router = AdaptiveRouter()
    plan, analysis, latency_ms = router.route("BM25 vs semantic embeddings")
    meta = router.build_metadata(plan, analysis)

    assert latency_ms >= 0.0
    assert meta.query_type == "hybrid"
    assert meta.selected_strategy == "hybrid"


def test_adaptive_analyzer_and_policy_edge_cases():
    analyzer = QueryAnalyzer()
    policy = AdaptivePolicy()

    # Empty and whitespace queries
    empty_analysis = analyzer.analyze("")
    assert empty_analysis.query_type == QueryType.AMBIGUOUS

    ws_analysis = analyzer.analyze("   \n\t  ")
    assert ws_analysis.query_type == QueryType.AMBIGUOUS

    # Low confidence fallback explicitly represented in reason
    low_conf_analysis = QueryAnalysis(
        query="unclear query",
        query_type=QueryType.SEMANTIC,
        token_count=2,
        keyword_score=0.1,
        semantic_score=0.3,
        ambiguity_score=0.1,
        confidence=0.40,
        signals=[]
    )
    fallback_plan = policy.create_plan(low_conf_analysis)
    assert fallback_plan.strategy == "dense"
    assert "Low confidence" in fallback_plan.reason


