"""Macro retrieval metrics and paired bootstrap over queries."""
import math
import numpy as np


def evaluate(ranking, relevant):
    ids = [d for d, _ in ranking]
    if len(set(ids)) != len(ids):
        raise ValueError("Ranking contains duplicate documents")
    relevant = {d: r for d, r in relevant.items() if r > 0}
    if not relevant:
        raise ValueError("Evaluation requires at least one positive judgment")
    ideal = sorted(relevant.values(), reverse=True)[:10]
    idcg = sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(ideal))
    dcg = sum((2 ** relevant.get(d, 0) - 1) / math.log2(i + 2)
              for i, d in enumerate(ids[:10]))
    mrr = next((1 / (i + 1) for i, d in enumerate(ids[:10]) if d in relevant), 0.0)
    return {"ndcg@10": dcg / idcg, "mrr@10": mrr,
            "recall@10": len(set(ids[:10]) & relevant.keys()) / len(relevant),
            "recall@100": len(set(ids[:100]) & relevant.keys()) / len(relevant)}


def paired_bootstrap(differences, samples=10000, seed=42):
    diff = np.asarray(differences, dtype=np.float64)
    if diff.ndim != 1 or not len(diff):
        raise ValueError("Bootstrap needs a nonempty vector of paired differences")
    rng = np.random.default_rng(seed)
    means = diff[rng.integers(0, len(diff), size=(samples, len(diff)))].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    return {"mean_delta": float(diff.mean()), "ci95_low": float(lo), "ci95_high": float(hi),
            "wins": int((diff > 1e-12).sum()), "ties": int((abs(diff) <= 1e-12).sum()),
            "losses": int((diff < -1e-12).sum()), "samples": samples, "seed": seed}
