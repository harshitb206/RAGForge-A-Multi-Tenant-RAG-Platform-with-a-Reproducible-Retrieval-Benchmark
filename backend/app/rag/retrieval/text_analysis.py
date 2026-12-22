"""Text analysis for lexical (BM25) retrieval.

Two analyzers are supported:

    basic    lowercase, strip punctuation, split on whitespace (original behaviour)
    english  basic + Lucene's default English stop-word list + Snowball (Porter2) stemming

Stemming lets "regulation", "regulated" and "regulates" match each other, which matters for
scientific text where the same concept appears in many inflected forms. Index-time and
query-time analysis must use the same analyzer, so the BM25 index cache is keyed on it.
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import List

ANALYZERS = ("basic", "english")

# Lucene StandardAnalyzer / Anserini default English stop set.
ENGLISH_STOPWORDS = frozenset(
    "a an and are as at be but by for if in into is it no not of on or such that the their "
    "then there these they this to was will with".split()
)

_NON_WORD = re.compile(r"[^\w\s]")


@lru_cache(maxsize=1)
def _stemmer():
    import snowballstemmer

    return snowballstemmer.stemmer("english")


@lru_cache(maxsize=200_000)
def _stem(word: str) -> str:
    return _stemmer().stemWord(word)


def analyze(text: str, analyzer: str = "basic") -> List[str]:
    if analyzer not in ANALYZERS:
        raise ValueError(f"Unknown BM25 analyzer {analyzer!r}; expected one of {ANALYZERS}")
    if not text:
        return []
    tokens = [t for t in _NON_WORD.sub(" ", text.lower()).split() if t]
    if analyzer == "basic":
        return tokens
    return [_stem(t) for t in tokens if t not in ENGLISH_STOPWORDS]
