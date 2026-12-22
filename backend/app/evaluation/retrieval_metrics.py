import math
from typing import Any, Dict, List, Tuple


def _normalize_text(text: str) -> str:
    return " ".join(text.lower().strip().split())


def determine_matching_method(
    ground_truth_chunk_ids: List[str],
    ground_truth_document_ids: List[str],
    ground_truth_text_snippets: List[str],
) -> str:
    if ground_truth_chunk_ids and len(ground_truth_chunk_ids) > 0:
        return "chunk_id"
    if ground_truth_document_ids and len(ground_truth_document_ids) > 0:
        return "document_id"
    if ground_truth_text_snippets and len(ground_truth_text_snippets) > 0:
        return "text_match"
    return "chunk_id"


def evaluate_chunk_relevance(
    chunk: Dict[str, Any],
    ground_truth_chunk_ids: List[str],
    ground_truth_document_ids: List[str],
    ground_truth_text_snippets: List[str],
    relevance_grades: Dict[str, float],
    matching_method: str,
) -> Tuple[bool, float]:
    """Determines whether a retrieved chunk is relevant and calculates its grade."""
    chunk_id = str(chunk.get("id") or chunk.get("chunk_id") or "")
    doc_id = str(chunk.get("document_id") or "")
    content = str(chunk.get("content") or chunk.get("text") or "")

    if matching_method == "chunk_id":
        gt_ids = [str(gid) for gid in ground_truth_chunk_ids]
        is_rel = chunk_id in gt_ids
        grade = relevance_grades.get(chunk_id, 1.0 if is_rel else 0.0)
        return is_rel, grade

    elif matching_method == "document_id":
        gt_docs = [str(gdoc) for gdoc in ground_truth_document_ids]
        is_rel = doc_id in gt_docs
        grade = relevance_grades.get(doc_id, 1.0 if is_rel else 0.0)
        return is_rel, grade

    elif matching_method == "text_match":
        norm_content = _normalize_text(content)
        for snippet in ground_truth_text_snippets:
            norm_snippet = _normalize_text(snippet)
            if norm_snippet and (norm_snippet in norm_content or norm_content in norm_snippet):
                grade = relevance_grades.get(snippet, 1.0)
                return True, grade
        return False, 0.0

    return False, 0.0


def calculate_retrieval_metrics(
    retrieved_chunks: List[Dict[str, Any]],
    ground_truth_chunk_ids: List[str],
    ground_truth_document_ids: List[str],
    ground_truth_text_snippets: List[str],
    relevance_grades: Dict[str, float] = None,
) -> Dict[str, Any]:
    """Calculates Precision@K, Recall@K, MRR, and NDCG@K for a query."""
    if relevance_grades is None:
        relevance_grades = {}

    matching_method = determine_matching_method(
        ground_truth_chunk_ids, ground_truth_document_ids, ground_truth_text_snippets
    )

    # 1. Determine total relevant count in ground truth
    if matching_method == "chunk_id":
        total_relevant = len(ground_truth_chunk_ids)
        all_possible_grades = [relevance_grades.get(str(gid), 1.0) for gid in ground_truth_chunk_ids]
    elif matching_method == "document_id":
        total_relevant = len(ground_truth_document_ids)
        all_possible_grades = [relevance_grades.get(str(gdoc), 1.0) for gdoc in ground_truth_document_ids]
    else:
        total_relevant = len(ground_truth_text_snippets)
        all_possible_grades = [relevance_grades.get(snip, 1.0) for snip in ground_truth_text_snippets]

    # Evaluate each retrieved chunk
    relevance_flags: List[bool] = []
    grades: List[float] = []

    for chunk in retrieved_chunks:
        is_rel, grade = evaluate_chunk_relevance(
            chunk,
            ground_truth_chunk_ids,
            ground_truth_document_ids,
            ground_truth_text_snippets,
            relevance_grades,
            matching_method,
        )
        relevance_flags.append(is_rel)
        grades.append(grade if is_rel else 0.0)

    # Calculate Reciprocal Rank (MRR)
    first_rel_rank = 0
    for idx, is_rel in enumerate(relevance_flags, start=1):
        if is_rel:
            first_rel_rank = idx
            break

    mrr = (1.0 / first_rel_rank) if first_rel_rank > 0 else 0.0

    # Calculate Precision@K and Recall@K for K in [1, 3, 5, 10]
    ks = [1, 3, 5, 10]
    precision_at_k: Dict[str, float] = {}
    recall_at_k: Dict[str, float] = {}

    for k in ks:
        top_k_flags = relevance_flags[:k]
        rel_in_top_k = sum(1 for f in top_k_flags if f)
        precision_at_k[f"p@{k}"] = round(rel_in_top_k / k, 4)
        recall_at_k[f"r@{k}"] = round(rel_in_top_k / total_relevant, 4) if total_relevant > 0 else 0.0

    # Calculate NDCG@K for K in [5, 10]
    ndcg_at_k: Dict[str, float] = {}
    for k in [5, 10]:
        top_k_grades = grades[:k]
        # Calculate DCG@K
        dcg = 0.0
        for i, g in enumerate(top_k_grades, start=1):
            dcg += (math.pow(2, g) - 1.0) / math.log2(i + 1)

        # Calculate IDCG@K (ideal ordering of all possible grades)
        sorted_ideal_grades = sorted(all_possible_grades, reverse=True)[:k]
        idcg = 0.0
        for i, g in enumerate(sorted_ideal_grades, start=1):
            idcg += (math.pow(2, g) - 1.0) / math.log2(i + 1)

        ndcg = (dcg / idcg) if idcg > 0 else 0.0
        ndcg_at_k[f"ndcg@{k}"] = round(ndcg, 4)

    return {
        "matching_method": matching_method,
        "mrr": round(mrr, 4),
        "first_relevant_rank": first_rel_rank,
        "precision": precision_at_k,
        "recall": recall_at_k,
        "ndcg": ndcg_at_k,
        "total_ground_truth_items": total_relevant,
        "total_retrieved": len(retrieved_chunks),
    }
