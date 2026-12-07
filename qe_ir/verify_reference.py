"""Optional independent metric cross-check with the trec_eval implementation."""
import argparse
import csv
import importlib.metadata
import json
from pathlib import Path

import pytrec_eval

from .data import load, write_json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", default="results/full")
    p.add_argument("--data", default="data/scifact")
    args = p.parse_args()
    root = Path(args.results)
    manifest = json.loads((root / "manifest.json").read_text())
    _, _, qrels = load(args.data, manifest["split"])
    with (root / "per_query.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    values = {(r["method"], r["query_id"]): r for r in rows}
    full = pytrec_eval.RelevanceEvaluator(qrels, {"ndcg_cut.10", "recall.10", "recall.100"})
    reciprocal = pytrec_eval.RelevanceEvaluator(qrels, {"recip_rank"})
    errors = []
    for method in sorted({r["method"] for r in rows}):
        run, run10 = {}, {}
        with (root / f"{method}.trec").open() as f:
            for line in f:
                qid, _, did, rank, _, _ = line.split()
                # trec_eval sorts by score, not rank. Encode the exact saved order,
                # avoiding a different tie-breaking rule for equal BM25 scores.
                run.setdefault(qid, {})[did] = 1 / int(rank)
                if int(rank) <= 10:
                    run10.setdefault(qid, {})[did] = 1 / int(rank)
        reference = full.evaluate(run)
        reference_mrr = reciprocal.evaluate(run10)
        for qid, result in reference.items():
            mapping = {"ndcg@10": result["ndcg_cut_10"], "recall@10": result["recall_10"],
                       "recall@100": result["recall_100"], "mrr@10": reference_mrr[qid]["recip_rank"]}
            for metric, value in mapping.items():
                error = abs(value - float(values[method, qid][metric]))
                if error >= 1e-12:
                    raise ValueError(f"Reference mismatch: {method}/{qid}/{metric}: {error}")
                errors.append(error)
    write_json(root / "reference_evaluation.json", {
        "status": "PASS", "reference_package": "pytrec-eval-terrier",
        "version": importlib.metadata.version("pytrec-eval-terrier"),
        "per_query_metric_values_checked": len(errors), "max_absolute_error": max(errors),
        "note": "Exact serialized rank order encoded as reciprocal-rank scores for tie consistency. "
                "MRR@10 checked with recip_rank on rankings truncated to 10."})
    print(f"trec_eval reference PASS: {len(errors)} metric values; max error={max(errors):.3g}")


if __name__ == "__main__":
    main()
