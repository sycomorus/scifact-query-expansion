"""Posting-list BM25 with explicitly linear query term frequency."""
import math
import re
from collections import Counter, defaultdict
from functools import lru_cache

import numpy as np
from nltk.stem import PorterStemmer

# Fixed local list: no network-dependent NLTK resources. Negations are retained.
STOPWORDS = frozenset("""a an the and or but if then else as at by for from in into of on
onto to with is am are was were be been being it its this that these those there here
he she they we you i his her their our your my me him them us who whom whose which
what when where why how can could may might shall should will would do does did
have has had having such than also very each both either other some any all
about above below between during before after through over under up down out""".split())
STEMMER = PorterStemmer()


@lru_cache(maxsize=100000)
def stem(word):
    return STEMMER.stem(word)


def tokenize(text):
    return [stem(t) for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS]


class BM25:
    def __init__(self, corpus, k1=1.2, b=0.75):
        if k1 <= 0 or not 0 <= b <= 1:
            raise ValueError("BM25 requires k1 > 0 and 0 <= b <= 1")
        self.ids = sorted(corpus)
        if not self.ids:
            raise ValueError("Empty corpus")
        self.term_counts = [Counter(tokenize(corpus[d].get("title", "") + " " + corpus[d]["text"]))
                            for d in self.ids]
        lengths = np.array([sum(c.values()) for c in self.term_counts], dtype=np.float64)
        self.avgdl = float(lengths.mean())
        if self.avgdl == 0:
            raise ValueError("All documents are empty after tokenization")
        postings = defaultdict(list)
        for i, counts in enumerate(self.term_counts):
            for term, freq in counts.items():
                postings[term].append((i, freq))
        self.idf, self.postings = {}, {}
        norm = k1 * (1 - b + b * lengths / self.avgdl)
        for term, entries in postings.items():
            index = np.array([i for i, _ in entries], dtype=np.int32)
            tf = np.array([f for _, f in entries], dtype=np.float64)
            idf = math.log(1 + (len(self.ids) - len(entries) + 0.5) / (len(entries) + 0.5))
            self.idf[term] = idf
            self.postings[term] = (index, idf * tf * (k1 + 1) / (tf + norm[index]))

    def scores(self, weights):
        scores = np.zeros(len(self.ids), dtype=np.float64)
        for term, weight in weights.items():
            if weight < 0 or not math.isfinite(weight):
                raise ValueError("Query weights must be finite and nonnegative")
            if term in self.postings:
                indices, contributions = self.postings[term]
                scores[indices] += weight * contributions
        return scores

    def rank(self, weights, top_k=100):
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        scores = self.scores(weights)
        # IDs were sorted: stable sorting provides deterministic tie breaking.
        order = np.argsort(-scores, kind="stable")[:top_k]
        return [(self.ids[i], float(scores[i])) for i in order]

    def feedback(self, query, top_docs=3, top_terms=10, mass=0.5):
        """Simple TF-IDF PRF, explicitly NOT RM3.

        Top documents contribute equally. Within each document use relative TF
        times collection IDF, exclude original terms, select top terms. Total
        feedback query weight is mass * original query token count.
        """
        original = Counter(tokenize(query))
        weights = Counter()
        first = self.rank(original, top_docs)
        id_to_index = {d: i for i, d in enumerate(self.ids)}
        for did, score in first:
            if score <= 0:
                continue
            counts = self.term_counts[id_to_index[did]]
            length = sum(counts.values())
            for term, tf in counts.items():
                if term not in original and len(term) >= 3:
                    weights[term] += tf / length * self.idf[term]
        selected = sorted(weights, key=lambda t: (-weights[t], t))[:top_terms]
        total = sum(weights[t] for t in selected)
        expanded = dict(original)
        if total:
            for term in selected:
                expanded[term] = mass * sum(original.values()) * weights[term] / total
        return expanded
