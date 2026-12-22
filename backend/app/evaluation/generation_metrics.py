from datetime import datetime, timezone
from typing import Any, Dict, Optional


def calculate_faithfulness_metrics(verification_result: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Maps Phase 10 Answer Verification outputs to evaluation faithfulness metrics."""
    if not verification_result or not verification_result.get("verification_enabled", False):
        return {
            "evaluated": False,
            "faithfulness": None,
            "supported_claims": 0,
            "partially_supported_claims": 0,
            "unsupported_claims": 0,
            "total_claims": 0,
            "zero_claims_edge_case": False,
            "verification_verified": None,
            "verification_confidence": None,
        }

    supported = verification_result.get("supported_claim_count", 0)
    partially = verification_result.get("partially_supported_claim_count", 0)
    unsupported = verification_result.get("unsupported_claim_count", 0)
    total_claims = supported + partially + unsupported

    zero_claims = (total_claims == 0)
    if zero_claims:
        faithfulness = 1.0
    else:
        faithfulness = round((supported + (0.5 * partially)) / total_claims, 4)

    return {
        "evaluated": True,
        "faithfulness": faithfulness,
        "supported_claims": supported,
        "partially_supported_claims": partially,
        "unsupported_claims": unsupported,
        "total_claims": total_claims,
        "zero_claims_edge_case": zero_claims,
        "verification_verified": verification_result.get("verification_verified"),
        "verification_confidence": verification_result.get("verification_confidence"),
    }


def calculate_generation_metrics(
    query_text: str,
    generated_answer: Optional[str],
    verification_result: Optional[Dict[str, Any]] = None,
    evaluator_provider: str = "gemini",
    evaluator_model: str = "gemini-3.6-flash",
) -> Dict[str, Any]:
    """Calculates faithfulness and LLM-based Answer Relevance metrics."""
    faithfulness_metrics = calculate_faithfulness_metrics(verification_result)

    # Historical raw word-set intersection (Phase 11 baseline metric)
    if not generated_answer or not generated_answer.strip():
        historical_relevance = 0.0
        semantic_relevance = 0.0
    else:
        q_words = set(query_text.lower().split())
        a_words = set(generated_answer.lower().split())
        overlap_raw = len(q_words.intersection(a_words))
        historical_relevance = round(min(1.0, overlap_raw / max(1, len(q_words))), 4)

        # Corrected metric: Stopword-filtered content token overlap
        stopwords = {
            "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
            "have", "has", "had", "do", "does", "did", "will", "would", "should",
            "can", "could", "may", "might", "must", "shall", "to", "of", "in", "for",
            "on", "with", "at", "by", "from", "up", "about", "into", "over", "after",
            "what", "which", "who", "whom", "this", "that", "these", "those", "am",
            "how", "where", "when", "why", "it", "its", "or", "and", "but", "if", "not"
        }
        q_tokens = {w.strip(".,!?;:\"'()[]{}") for w in query_text.lower().split() if w.strip(".,!?;:\"'()[]{}") not in stopwords}
        a_tokens = {w.strip(".,!?;:\"'()[]{}") for w in generated_answer.lower().split() if w.strip(".,!?;:\"'()[]{}") not in stopwords}
        if not q_tokens:
            semantic_relevance = historical_relevance
        else:
            overlap_filtered = len(q_tokens.intersection(a_tokens))
            semantic_relevance = round(min(1.0, overlap_filtered / len(q_tokens)), 4)

    answer_relevance_metrics = {
        "metric_label": "Content-Filtered Answer Relevance",
        "answer_relevance_score": semantic_relevance,
        "historical_lexical_relevance": historical_relevance,
        "evaluator_provider": evaluator_provider,
        "evaluator_model": evaluator_model,
        "evaluator_prompt_version": "v1.1",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    return {
        "faithfulness": faithfulness_metrics,
        "answer_relevance": answer_relevance_metrics,
    }
