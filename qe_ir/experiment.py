"""Run frozen baseline/ablation experiments on exactly the same queries."""
import argparse
import csv
import json
import platform
import time
from collections import Counter
from pathlib import Path

import numpy as np

from .data import digest, load, write_json
from .metrics import evaluate, paired_bootstrap
from .retrieval import BM25, STOPWORDS, tokenize

METRICS = ("ndcg@10", "mrr@10", "recall@10", "recall@100")


def read_expansions(path, queries, ids):
    records = {}
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            qid = str(item["query_id"])
            if qid in records:
                raise ValueError(f"Duplicate pseudo-document for {qid}")
            if qid not in queries or item["query"] != queries[qid]["text"]:
                raise ValueError(f"Pseudo-document does not match query {qid}")
            if not item["pseudo_document"].strip():
                raise ValueError(f"Empty pseudo-document for {qid}")
            records[qid] = item
    missing = set(ids) - records.keys()
    if missing:
        raise ValueError(f"Missing {len(missing)} pseudo-documents; do not silently skip test queries")
    return records


def run(args):
    corpus, queries, qrels = load(args.data, args.split)
    ids = sorted(qrels)
    if args.limit:
        ids = ids[:args.limit]
    expansions = read_expansions(args.expansions, queries, ids) if args.expansions else None
    started = time.perf_counter()
    index = BM25(corpus, args.k1, args.b)
    build_seconds = time.perf_counter() - started
    methods = ["bm25", "prf_tfidf"]
    if expansions is not None:
        methods += ["pseudo_only", "q2doc_n1", "q2doc_n5", "q2doc_n10"]
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    rows, times, all_results = [], {m: [] for m in methods}, {}
    for method in methods:
        method_rows = []
        with (output / f"{method}.trec").open("w", encoding="utf-8") as trec:
            for qid in ids:
                query = queries[qid]["text"]
                original = Counter(tokenize(query))
                started = time.perf_counter()
                if method == "bm25":
                    weights = original
                elif method == "prf_tfidf":
                    weights = index.feedback(query)
                else:
                    pseudo = Counter(tokenize(expansions[qid]["pseudo_document"]))
                    n = 0 if method == "pseudo_only" else int(method.removeprefix("q2doc_n"))
                    weights = Counter({t: n * freq for t, freq in original.items()}) + pseudo
                ranking = index.rank(weights, 100)
                elapsed = time.perf_counter() - started
                times[method].append(elapsed * 1000)
                scores = evaluate(ranking, qrels[qid])
                row = {"method": method, "query_id": qid, **scores, "search_ms": elapsed * 1000}
                rows.append(row)
                method_rows.append(row)
                for rank, (did, score) in enumerate(ranking, 1):
                    trec.write(f"{qid} Q0 {did} {rank} {score:.12f} {method}\n")
        all_results[method] = method_rows
    summary = []
    for method in methods:
        row = {"method": method, "queries": len(ids)}
        row.update({metric: float(np.mean([r[metric] for r in all_results[method]])) for metric in METRICS})
        row["mean_search_ms"] = float(np.mean(times[method]))
        row["p95_search_ms"] = float(np.quantile(times[method], 0.95))
        summary.append(row)
    for name, data in [("summary.csv", summary), ("per_query.csv", rows)]:
        with (output / name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    comparisons = {}
    # n5 vs BM25 is the prespecified primary comparison. Others are exploratory.
    for method in methods[1:]:
        comparisons[f"{method}_vs_bm25"] = paired_bootstrap([
            a["ndcg@10"] - b["ndcg@10"] for a, b in zip(all_results[method], all_results["bm25"])])
    if expansions is not None:
        comparisons["q2doc_n5_vs_q2doc_n1"] = paired_bootstrap([
            a["ndcg@10"] - b["ndcg@10"] for a, b in zip(all_results["q2doc_n5"], all_results["q2doc_n1"])])
    write_json(output / "comparisons.json", comparisons)
    manifest = {"split": args.split, "query_ids": ids, "documents": len(corpus),
                "full_split": len(ids) == len(qrels), "k1": args.k1, "b": args.b,
                "top_k": 100, "query_tf": "linear, no deduplication or saturation",
                "tokenizer": "lowercase [a-z0-9]+; fixed stop list; NLTK PorterStemmer default mode",
                "stopwords": sorted(STOPWORDS), "document_text": "title + space + abstract",
                "prf": {"top_docs": 3, "top_new_terms": 10, "feedback_mass": 0.5},
                "primary_comparison": "q2doc_n5 vs bm25, ndcg@10",
                "hyperparameters": "Preset before evaluating test; no tuning on test qrels",
                "python": platform.python_version(), "numpy": np.__version__,
                "index_build_seconds": build_seconds,
                "input_sha256": {f: digest(Path(args.data) / f) for f in
                                 ["corpus.jsonl", "queries.jsonl", f"qrels/{args.split}.tsv"]},
                "expansions_sha256": digest(args.expansions) if args.expansions else None,
                "source_sha256": {p.name: digest(p) for p in sorted(Path(__file__).parent.glob("*.py"))},
                "timing_note": "Sequential local search; excludes index building, model loading and generation. "
                               "PRF includes its first search. Tokenization/cache effects and shared load affect timings."}
    write_json(output / "manifest.json", manifest)
    for row in summary:
        print(f"{row['method']:14} nDCG@10={row['ndcg@10']:.4f} "
              f"MRR@10={row['mrr@10']:.4f} R@100={row['recall@100']:.4f}")
    print(f"Saved full results to {output}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default="data/scifact")
    p.add_argument("--split", choices=["train", "test"], default="test")
    p.add_argument("--expansions", help="Cached pseudo-document JSONL; omit to run baselines only")
    p.add_argument("--output", default="results/baselines")
    p.add_argument("--k1", type=float, default=1.2)
    p.add_argument("--b", type=float, default=0.75)
    p.add_argument("--limit", type=int, help="Smoke test only, recorded in manifest")
    args = p.parse_args()
    if args.limit is not None and args.limit < 1:
        p.error("limit must be positive")
    run(args)


if __name__ == "__main__":
    main()
