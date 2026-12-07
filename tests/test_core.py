import math
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import numpy as np

from qe_ir.data import write_json
from qe_ir.experiment import read_expansions
from qe_ir.metrics import evaluate, paired_bootstrap
from qe_ir.retrieval import BM25, tokenize


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.corpus = {"b": {"title": "", "text": "cat cat dog"},
                       "a": {"title": "", "text": "dog bird"}}
        self.index = BM25(self.corpus)

    def test_bm25_against_hand_calculation(self):
        expected = math.log(1 + 1.5 / 1.5) * (2 * 2.2) / (2 + 1.2 * (0.25 + 0.75 * 3 / 2.5))
        ranking = self.index.rank(Counter(tokenize("cat")))
        self.assertEqual(ranking[0][0], "b")
        self.assertAlmostEqual(ranking[0][1], expected)
        self.assertEqual(ranking[1][1], 0)

    def test_repeated_query_has_linear_influence(self):
        q, h = Counter(tokenize("cat dog")), Counter(tokenize("bird cat"))
        merged = Counter({t: 5 * c for t, c in q.items()}) + h
        np.testing.assert_allclose(self.index.scores(merged),
                                   5 * self.index.scores(q) + self.index.scores(h))
        self.assertEqual(self.index.rank(q), [(d, s / 5) for d, s in self.index.rank(
            Counter({t: 5 * c for t, c in q.items()}))])

    def test_tie_break_and_unknown_term(self):
        self.assertEqual(self.index.rank({"unknown": 1}), [("a", 0), ("b", 0)])

    def test_prf_preserves_original_and_bounds_mass(self):
        original = Counter(tokenize("cat"))
        expanded = self.index.feedback("cat", top_docs=1)
        self.assertEqual(expanded["cat"], 1)
        self.assertAlmostEqual(sum(expanded.values()) - sum(original.values()), 0.5)
        self.assertEqual(self.index.feedback("unknown"), {"unknown": 1})

    def test_negation_and_stemming(self):
        tokens = tokenize("The cells are not inhibited; no cell proliferation.")
        self.assertIn("not", tokens)
        self.assertIn("no", tokens)
        self.assertNotIn("the", tokens)
        self.assertEqual(tokens.count("cell"), 2)

    def test_invalid_parameters(self):
        with self.assertRaises(ValueError):
            BM25(self.corpus, b=2)
        with self.assertRaises(ValueError):
            self.index.scores({"cat": float("nan")})


class EvaluationTests(unittest.TestCase):
    def test_metrics_with_multiple_relevant_documents(self):
        ranking = [("x", 3), ("a", 2), ("b", 1)]
        result = evaluate(ranking, {"a": 1, "b": 1, "c": 1})
        expected = (1 / math.log2(3) + 1 / math.log2(4)) / (
            1 + 1 / math.log2(3) + 1 / math.log2(4))
        self.assertAlmostEqual(result["ndcg@10"], expected)
        self.assertEqual(result["mrr@10"], 0.5)
        self.assertEqual(result["recall@100"], 2 / 3)

    def test_graded_ndcg_and_cutoff(self):
        result = evaluate([("a", 2), ("b", 1)], {"a": 2, "b": 1})
        self.assertEqual(result["ndcg@10"], 1)
        ranking = [(str(i), 1) for i in range(10)] + [("a", 0)]
        result = evaluate(ranking, {"a": 1})
        self.assertEqual(result["mrr@10"], 0)
        self.assertEqual(result["recall@100"], 1)

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            evaluate([("a", 2), ("a", 1)], {"a": 1})

    def test_bootstrap_pairs_and_seed(self):
        first = paired_bootstrap([0.1] * 20, samples=100)
        self.assertAlmostEqual(first["ci95_low"], 0.1)
        self.assertAlmostEqual(first["ci95_high"], 0.1)
        self.assertEqual(first["wins"], 20)
        self.assertEqual(paired_bootstrap([1, -1, 0]), paired_bootstrap([1, -1, 0]))

    def test_no_silent_missing_or_stale_expansions(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "expansions.jsonl"
            write_json(p, {"query_id": "1", "query": "cat", "pseudo_document": "a cat"})
            # write_json is indented JSON; turn into one-line JSONL.
            import json
            p.write_text(json.dumps(json.loads(p.read_text())) + "\n")
            with self.assertRaises(ValueError):
                read_expansions(p, {"1": {"text": "cat"}}, ["1", "2"])
            with self.assertRaises(ValueError):
                read_expansions(p, {"1": {"text": "dog"}}, ["1"])


if __name__ == "__main__":
    unittest.main()
