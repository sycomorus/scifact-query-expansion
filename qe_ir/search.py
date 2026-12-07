"""Search SciFact and inspect the actual retrieved documents."""
import argparse
from collections import Counter

from .data import load
from .experiment import read_expansions
from .retrieval import BM25, tokenize


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default="data/scifact")
    q = p.add_mutually_exclusive_group(required=True)
    q.add_argument("--query", help="A new English claim or query")
    q.add_argument("--qid", help="A test query ID, optionally using its cached pseudo-document")
    p.add_argument("--method", choices=["bm25", "prf", "q2doc"], default="bm25")
    p.add_argument("--expansions", default="artifacts/expansions.test.jsonl")
    p.add_argument("--pseudo", help="Pseudo-document for a new --query")
    p.add_argument("--repeat", type=int, default=5)
    p.add_argument("--top-k", type=int, default=5)
    args = p.parse_args()
    if args.repeat < 0 or args.top_k < 1:
        p.error("repeat must be nonnegative and top-k positive")
    corpus, queries, qrels = load(args.data)
    if args.qid and args.qid not in qrels:
        p.error("qid must be in the test split")
    query = queries[args.qid]["text"] if args.qid else args.query
    index = BM25(corpus)
    original = Counter(tokenize(query))
    weights = original
    if args.method == "prf":
        weights = index.feedback(query)
    if args.method == "q2doc":
        pseudo = args.pseudo
        if args.qid:
            pseudo = read_expansions(args.expansions, queries, [args.qid])[args.qid]["pseudo_document"]
        if not pseudo:
            p.error("q2doc with a new query requires --pseudo")
        weights = Counter({t: args.repeat * c for t, c in original.items()}) + Counter(tokenize(pseudo))
        print(f"Pseudo-document (generated search aid): {pseudo}\n")
    print(f"Query: {query}\n")
    for rank, (did, score) in enumerate(index.rank(weights, args.top_k), 1):
        label = " [judged relevant]" if args.qid and did in qrels[args.qid] else ""
        print(f"{rank}. [{did}] {corpus[did]['title']}  score={score:.4f}{label}")
        print(corpus[did]["text"] + "\n")


if __name__ == "__main__":
    main()
