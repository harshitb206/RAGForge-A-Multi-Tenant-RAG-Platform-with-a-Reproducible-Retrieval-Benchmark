import pytest
from app.rag.verification.verifier import LocalAnswerVerifier
from app.rag.retrieval.types import RetrievedChunk


def test_answer_verifier_supported_answer():
    verifier = LocalAnswerVerifier()

    context = [
        RetrievedChunk(
            chunk_id="c1",
            document_id="00000000-0000-0000-0000-000000000001",
            document_name="Search.md",
            page_number=1,
            chunk_index=0,
            content="BM25Okapi is a lexical search algorithm that uses k1 and b hyper-parameters.",
            score=0.9,
        ),
    ]

    answer = "BM25Okapi is a lexical search algorithm. It uses k1 and b hyper-parameters."

    res = verifier.verify(answer, context)
    assert res.metadata.status in ["VERIFIED", "PARTIALLY_VERIFIED"]
    assert res.metadata.grounding_score > 0.5
    assert res.metadata.total_claims >= 1
    assert res.metadata.supported_claims >= 1


def test_answer_verifier_unsupported_answer():
    verifier = LocalAnswerVerifier()

    context = [
        RetrievedChunk(
            chunk_id="c1",
            document_id="00000000-0000-0000-0000-000000000001",
            document_name="Search.md",
            page_number=1,
            chunk_index=0,
            content="PostgreSQL supports vector similarity search via pgvector.",
            score=0.9,
        ),
    ]

    # Hallucinated answer claiming quantum computing features
    answer = "RAGForge uses quantum computing supercomputers for real-time temporal warp search."

    res = verifier.verify(answer, context)
    assert res.metadata.status == "UNSUPPORTED"
    assert res.metadata.grounding_score < 0.5
    assert res.metadata.unsupported_claims > 0


def test_answer_verifier_empty_inputs():
    verifier = LocalAnswerVerifier()
    res_empty_ans = verifier.verify("", [])
    assert res_empty_ans.metadata.status == "VERIFIED"
    assert res_empty_ans.metadata.total_claims == 0

    res_no_context = verifier.verify("BM25 works with tokens.", [])
    assert res_no_context.metadata.status == "UNSUPPORTED"
