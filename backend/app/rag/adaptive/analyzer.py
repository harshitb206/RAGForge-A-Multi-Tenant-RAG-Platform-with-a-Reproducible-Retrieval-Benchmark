import re
from typing import List, Tuple
from app.rag.adaptive.types import QueryAnalysis, QueryType


class QueryAnalyzer:
    """
    Lightweight, deterministic, local rule-based query analyzer.
    Extracts features and classifies queries into QueryType deterministically
    with zero external LLM or API calls. Query analysis latency is measured
    at runtime and recorded as query_analysis_latency_ms.
    """

    TECHNICAL_ACRONYMS = {
        "BM25", "BM25OKAPI", "RRF", "RAG", "LLM", "API", "SQL", "DB", "JSON",
        "JWT", "UUID", "URL", "HTTP", "HTTPS", "REST", "SDK", "CLI", "UI",
        "PDF", "CSV", "FAISS", "HNSW", "ANN", "IDF", "TFIDF", "TF", "GPU", "CPU"
    }

    QUESTION_WORDS = {
        "how", "why", "explain", "describe", "what", "where", "when", "who",
        "which", "understand", "summarize", "overview", "can", "could", "would", "should"
    }

    COMPARISON_WORDS = {
        "vs", "versus", "compare", "compared", "difference", "differences",
        "relationship", "between", "tradeoff", "tradeoffs", "pros", "cons"
    }

    AMBIGUOUS_PRONOUNS = {
        "it", "this", "that", "these", "those", "thing", "things", "stuff",
        "something", "anything", "them"
    }

    def __init__(self):
        self._camel_case_regex = re.compile(r'^[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+$')
        self._pascal_or_acronym_regex = re.compile(r'^[A-Z0-9]{2,}$')
        self._snake_case_regex = re.compile(r'^[a-z0-9]+(?:_[a-z0-9]+)+$')
        self._quoted_regex = re.compile(r'"([^"]+)"|\'([^\']+)\'')

    def analyze(self, query: str) -> QueryAnalysis:
        cleaned_query = query.strip()
        if not cleaned_query:
            return QueryAnalysis(
                query=query,
                query_type=QueryType.AMBIGUOUS,
                token_count=0,
                keyword_score=0.0,
                semantic_score=0.0,
                ambiguity_score=1.0,
                confidence=1.0,
                signals=["empty_query"]
            )

        raw_tokens = cleaned_query.split()
        lower_tokens = [t.strip(".,?!:;()[]{}'\"").lower() for t in raw_tokens]
        lower_tokens = [t for t in lower_tokens if t]
        token_count = len(lower_tokens)

        signals: List[str] = []

        # Feature Extraction
        has_quoted = bool(self._quoted_regex.search(cleaned_query))
        if has_quoted:
            signals.append("quoted_expression")

        tech_terms_found = []
        for token in raw_tokens:
            clean_t = token.strip(".,?!:;()[]{}'\"")
            if not clean_t:
                continue
            if clean_t.upper() in self.TECHNICAL_ACRONYMS:
                tech_terms_found.append(clean_t)
            elif self._camel_case_regex.match(clean_t):
                tech_terms_found.append(clean_t)
            elif self._snake_case_regex.match(clean_t):
                tech_terms_found.append(clean_t)
            elif self._pascal_or_acronym_regex.match(clean_t) and len(clean_t) >= 2:
                tech_terms_found.append(clean_t)

        if tech_terms_found:
            for tt in tech_terms_found:
                signals.append(f"technical_term:{tt}")

        question_words_found = [t for t in lower_tokens if t in self.QUESTION_WORDS]
        if question_words_found:
            for qw in question_words_found:
                signals.append(f"question_word:{qw}")

        comparison_found = [t for t in lower_tokens if t in self.COMPARISON_WORDS]
        if comparison_found:
            for cw in comparison_found:
                signals.append(f"comparison:{cw}")

        ambiguous_found = [t for t in lower_tokens if t in self.AMBIGUOUS_PRONOUNS]
        if ambiguous_found:
            for ap in ambiguous_found:
                signals.append(f"ambiguous_pronoun:{ap}")

        # Scoring
        # Keyword Score
        kw_points = 0.0
        if tech_terms_found:
            kw_points += 0.5 + min(0.3, len(tech_terms_found) * 0.15)
        if has_quoted:
            kw_points += 0.3
        if any(c.isdigit() for c in cleaned_query):
            kw_points += 0.1
            signals.append("contains_numbers")

        # Semantic Score
        sem_points = 0.0
        if question_words_found:
            sem_points += 0.4
        if comparison_found:
            sem_points += 0.3
        if token_count >= 4:
            sem_points += min(0.3, (token_count - 3) * 0.05)

        # Ambiguity Score
        amb_points = 0.0
        if ambiguous_found:
            # If there are ambiguous pronouns AND no specific tech terms
            if not tech_terms_found:
                amb_points += 0.6
            else:
                amb_points += 0.2
        if token_count < 4:
            if not tech_terms_found and not has_quoted:
                amb_points += 0.4
                signals.append(f"short_query:{token_count}_tokens")

        # Normalize Scores
        keyword_score = min(1.0, max(0.0, kw_points))
        semantic_score = min(1.0, max(0.0, sem_points))
        ambiguity_score = min(1.0, max(0.0, amb_points))

        # Classification Logic
        # 1. Ambiguous check first
        if ambiguity_score >= 0.6 and keyword_score < 0.4:
            query_type = QueryType.AMBIGUOUS
            confidence = min(0.95, 0.5 + ambiguity_score * 0.4)
            reason = "Query contains ambiguous pronouns or generic short phrasing without domain entities."
        # 2. Hybrid check (strong keyword AND strong semantic/comparison)
        elif (keyword_score >= 0.4 and semantic_score >= 0.4) or comparison_found:
            query_type = QueryType.HYBRID
            confidence = min(0.95, (keyword_score + semantic_score) / 2.0 + (0.1 if comparison_found else 0.0))
            reason = "Query contains both technical/keyword identifiers and natural language/comparative phrasing."
        # 3. Keyword check
        elif keyword_score > semantic_score:
            query_type = QueryType.KEYWORD
            confidence = min(0.95, 0.5 + keyword_score * 0.4)
            reason = "Query is dominated by technical terms, acronyms, or exact keyword identifiers."
        # 4. Semantic check
        else:
            query_type = QueryType.SEMANTIC
            confidence = min(0.95, 0.5 + semantic_score * 0.4)
            reason = "Query is phrased as a natural language question or conceptual request."

        return QueryAnalysis(
            query=query,
            query_type=query_type,
            token_count=token_count,
            keyword_score=round(keyword_score, 3),
            semantic_score=round(semantic_score, 3),
            ambiguity_score=round(ambiguity_score, 3),
            confidence=round(confidence, 3),
            signals=signals
        )
