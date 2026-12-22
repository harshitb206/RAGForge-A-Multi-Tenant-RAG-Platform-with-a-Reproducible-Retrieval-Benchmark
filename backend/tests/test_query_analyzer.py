import pytest
from app.rag.adaptive.analyzer import QueryAnalyzer
from app.rag.adaptive.types import QueryType


def test_query_analyzer_mandatory_cases():
    analyzer = QueryAnalyzer()

    # 1. Keyword-heavy query
    res_kw = analyzer.analyze("BM25Okapi parameters")
    assert res_kw.query_type == QueryType.KEYWORD
    assert res_kw.keyword_score > res_kw.semantic_score
    assert any("BM25Okapi" in s for s in res_kw.signals)

    # 2. Semantic query
    res_sem = analyzer.analyze("How does semantic search work?")
    assert res_sem.query_type == QueryType.SEMANTIC
    assert res_sem.semantic_score > res_sem.keyword_score
    assert any("how" in s for s in res_sem.signals)

    # 3. Hybrid query
    res_hyb = analyzer.analyze("BM25 vs semantic embeddings")
    assert res_hyb.query_type == QueryType.HYBRID
    assert any("vs" in s for s in res_hyb.signals)

    # 4. Ambiguous query
    res_amb = analyzer.analyze("How does it work?")
    assert res_amb.query_type == QueryType.AMBIGUOUS
    assert res_amb.ambiguity_score >= 0.6
    assert any("it" in s for s in res_amb.signals)


def test_query_analyzer_empty_and_short_queries():
    analyzer = QueryAnalyzer()

    empty_res = analyzer.analyze("   ")
    assert empty_res.query_type == QueryType.AMBIGUOUS
    assert empty_res.confidence == 1.0

    short_generic = analyzer.analyze("tell me this")
    assert short_generic.query_type == QueryType.AMBIGUOUS
