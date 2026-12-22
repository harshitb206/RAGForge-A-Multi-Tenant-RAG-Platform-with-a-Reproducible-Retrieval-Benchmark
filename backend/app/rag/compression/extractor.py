import re
from typing import List, Tuple, Set


class SentenceExtractor:
    """
    Local, deterministic sentence relevance extractor.
    Splits text into sentences, scores sentence relevance relative to query,
    and extracts top query-relevant sentences while preserving key technical terms.
    """

    TECHNICAL_ACRONYMS = {
        "BM25", "BM25OKAPI", "RRF", "RAG", "LLM", "API", "SQL", "DB", "JSON",
        "JWT", "UUID", "URL", "HTTP", "HTTPS", "REST", "SDK", "CLI", "UI",
        "PDF", "CSV", "FAISS", "HNSW", "ANN", "IDF", "TFIDF", "TF", "GPU", "CPU"
    }

    def __init__(self):
        self._camel_case_regex = re.compile(r'^[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+$')
        self._pascal_or_acronym_regex = re.compile(r'^[A-Z0-9]{2,}$')
        self._snake_case_regex = re.compile(r'^[a-z0-9]+(?:_[a-z0-9]+)+$')
        self._sentence_split_regex = re.compile(r'(?<=[.!?])\s+|\n+')

    def split_sentences(self, text: str) -> List[str]:
        raw_parts = self._sentence_split_regex.split(text)
        sentences = [p.strip() for p in raw_parts if p and len(p.strip()) > 3]
        return sentences if sentences else ([text.strip()] if text.strip() else [])

    def extract_tech_terms(self, text: str) -> Set[str]:
        terms = set()
        tokens = text.split()
        for token in tokens:
            clean_t = token.strip(".,?!:;()[]{}'\"")
            if not clean_t:
                continue
            if clean_t.upper() in self.TECHNICAL_ACRONYMS:
                terms.add(clean_t.lower())
            elif self._camel_case_regex.match(clean_t):
                terms.add(clean_t.lower())
            elif self._snake_case_regex.match(clean_t):
                terms.add(clean_t.lower())
            elif self._pascal_or_acronym_regex.match(clean_t) and len(clean_t) >= 2:
                terms.add(clean_t.lower())
        return terms

    def score_sentence(self, sentence: str, query_tokens: Set[str], query_tech_terms: Set[str], query: str) -> float:
        s_lower = sentence.lower()
        s_tokens = set(re.findall(r'\w+', s_lower))

        if not s_tokens:
            return 0.0

        # 1. Token Overlap
        overlap = s_tokens.intersection(query_tokens)
        overlap_score = len(overlap) / max(1, len(query_tokens))

        # 2. Tech Terms Match
        s_tech_terms = self.extract_tech_terms(sentence)
        tech_match = s_tech_terms.intersection(query_tech_terms)
        tech_score = 0.4 if tech_match else 0.0

        # 3. Exact Substring Match
        substring_score = 0.3 if query.lower() in s_lower else 0.0

        # 4. Number / Digit Match
        num_score = 0.1 if any(c.isdigit() for c in sentence) and any(c.isdigit() for c in query) else 0.0

        return min(1.0, overlap_score + tech_score + substring_score + num_score)

    def extract_relevant_sentences(
        self,
        text: str,
        query: str,
        min_relevance: float = 0.15,
        max_sentences: int = 5
    ) -> List[str]:
        sentences = self.split_sentences(text)
        if not sentences:
            return []

        query_tokens = set(re.findall(r'\w+', query.lower()))
        query_tech_terms = self.extract_tech_terms(query)

        scored_sentences: List[Tuple[int, str, float]] = []
        for idx, sentence in enumerate(sentences):
            score = self.score_sentence(sentence, query_tokens, query_tech_terms, query)
            if score >= min_relevance or len(sentences) == 1:
                scored_sentences.append((idx, sentence, score))

        if not scored_sentences:
            # Fallback: if no sentence meets min_relevance, return first sentence
            return [sentences[0]]

        # Sort by score descending to select top sentences
        scored_sentences.sort(key=lambda x: x[2], reverse=True)
        retained = scored_sentences[:max_sentences]

        # Sort retained sentences back into original document order
        retained.sort(key=lambda x: x[0])
        return [s[1] for s in retained]
