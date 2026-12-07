"""Verify provenance, query coverage and serialized rankings against metrics."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from .data import digest, load, write_json
from .experiment import METRICS, read_expansions
from .metrics import evaluate, paired_bootstrap


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", default="results/full")
    p.add_argument("--data", default="data/scifact")
    p.add_argument("--expansions", default="artifacts/expansions.test.jsonl")
    args = p.parse_args()
    root = Path(args.results)
    manifest = json.loads((root / "manifest.json").read_text())
    corpus, queries, qrels = load(args.data, manifest["split"])
    ids = manifest["query_ids"]
    check(manifest["full_split"] and set(ids) == set(qrels), "Not a full-split evaluation")
    for filename, expected in manifest["input_sha256"].items():
        check(digest(Path(args.data) / filename) == expected, f"Input changed: {filename}")
    for filename, expected in manifest["source_sha256"].items():
        check(digest(Path(__file__).parent / filename) == expected, f"Code changed: {filename}")
    check(digest(args.expansions) == manifest["expansions_sha256"], "Expansion cache changed")
    expanded = read_expansions(args.expansions, queries, ids)
    check(set(expanded) == set(ids), "Unexpected queries in formal generation cache")
    with (root / "summary.csv").open(newline="") as f:
        summary = list(csv.DictReader(f))
    with (root / "per_query.csv").open(newline="") as f:
        per_query = list(csv.DictReader(f))
    rows = {(r["method"], r["query_id"]): r for r in per_query}
    check(len(rows) == len(per_query) == len(ids) * len(summary), "Wrong per-query metric coverage")
    recomputed = {}
    for method_row in summary:
        method = method_row["method"]
        check(int(method_row["queries"]) == len(ids), f"Wrong query count for {method}")
        rankings = {}
        with (root / f"{method}.trec").open() as f:
            for line in f:
                qid, iteration, did, rank, score, tag = line.split()
                check(qid in qrels and did in corpus and iteration == "Q0" and tag == method,
                      f"Malformed TREC row: {line}")
                ranking = rankings.setdefault(qid, [])
                check(int(rank) == len(ranking) + 1 and math.isfinite(float(score)), "Bad rank or score")
                if ranking:
                    check(float(score) <= ranking[-1][1] + 1e-10, "Scores not monotonic")
                ranking.append((did, float(score)))
        check(set(rankings) == set(ids), f"Run query coverage differs: {method}")
        values = []
        for qid in ids:
            check(len(rankings[qid]) == min(100, len(corpus)), "Wrong ranking depth")
            actual = evaluate(rankings[qid], qrels[qid])
            values.append(actual)
            recomputed[method, qid] = actual
            for metric in METRICS:
                check(abs(actual[metric] - float(rows[method, qid][metric])) < 1e-12,
                      f"Per-query mismatch: {method}/{qid}/{metric}")
        for metric in METRICS:
            check(abs(float(np.mean([v[metric] for v in values])) - float(method_row[metric])) < 1e-12,
                  f"Summary mismatch: {method}/{metric}")
    for key, expected in json.loads((root / "comparisons.json").read_text()).items():
        method, baseline = key.split("_vs_")
        actual = paired_bootstrap([recomputed[method, q]["ndcg@10"] - recomputed[baseline, q]["ndcg@10"]
                                   for q in ids])
        check(actual == expected, f"Bootstrap comparison changed: {key}")
    result = {"status": "PASS", "documents": len(corpus), "queries": len(ids),
              "methods": [r["method"] for r in summary], "rankings_checked": len(rows),
              "checks": ["input/code/cache hashes", "complete query coverage", "TREC format and score order",
                         "ranking depth and duplicate documents", "per-query and aggregate metrics",
                         "paired bootstrap reproducibility"],
              "output_sha256": {p.name: digest(p) for p in sorted(root.iterdir())
                                if p.is_file() and p.name != "verification.json"}}
    write_json(root / "verification.json", result)
    print(f"PASS: {len(corpus)} documents, {len(ids)} queries, {len(summary)} methods; "
          f"{len(rows)} serialized rankings checked.")


if __name__ == "__main__":
    main()
