from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable


TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "can",
    "do",
    "does",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "my",
    "need",
    "of",
    "on",
    "or",
    "the",
    "to",
    "uk",
    "visa",
    "what",
    "with",
}


@dataclass(frozen=True)
class BM25Document:
    id: str
    text: str


class BM25Scorer:
    def __init__(self, *, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b

    def score(self, *, query: str, documents: Iterable[BM25Document]) -> dict[str, float]:
        docs = list(documents)
        if not docs:
            return {}

        query_terms = tokenize(query)
        if not query_terms:
            return {doc.id: 0.0 for doc in docs}

        term_frequencies: dict[str, Counter[str]] = {}
        document_frequencies: Counter[str] = Counter()
        lengths: dict[str, int] = {}

        for doc in docs:
            terms = tokenize(doc.text)
            frequencies = Counter(terms)
            term_frequencies[doc.id] = frequencies
            lengths[doc.id] = len(terms)
            document_frequencies.update(frequencies.keys())

        avgdl = sum(lengths.values()) / len(docs) if docs else 0.0
        if avgdl == 0:
            return {doc.id: 0.0 for doc in docs}

        scores: dict[str, float] = {}
        total_docs = len(docs)
        for doc in docs:
            score = 0.0
            doc_length = lengths[doc.id]
            frequencies = term_frequencies[doc.id]
            for term in query_terms:
                term_frequency = frequencies.get(term, 0)
                if term_frequency == 0:
                    continue
                idf = math.log(1 + (total_docs - document_frequencies[term] + 0.5) / (document_frequencies[term] + 0.5))
                denominator = term_frequency + self.k1 * (1 - self.b + self.b * doc_length / avgdl)
                score += idf * (term_frequency * (self.k1 + 1) / denominator)
            scores[doc.id] = score

        return scores


def tokenize(value: str) -> list[str]:
    return [
        token
        for token in TOKEN_RE.findall(value.lower())
        if len(token) >= 2 and token not in STOPWORDS
    ]
