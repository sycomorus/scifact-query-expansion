"""Refresh report tables/figures from the frozen, observed experiment artifacts."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np
from qe_ir.data import digest, load, write_json
from qe_ir.retrieval import tokenize


def main():
    dest = ROOT / "reports"
    generated = dest / "generated"
    figures = dest / "figures"
    generated.mkdir(exist_ok=True)
    figures.mkdir(exist_ok=True)
    results = ROOT / "results/full"
    with (results / "summary.csv").open() as f:
        summary = list(csv.DictReader(f))
    with (results / "per_query.csv").open() as f:
        rows = list(csv.DictReader(f))
    scores = {(r["method"], r["query_id"]): float(r["ndcg@10"]) for r in rows}
    comparisons = json.loads((results / "comparisons.json").read_text())
    corpus, queries, qrels = load(ROOT / "data/scifact")
    expansions = {r["query_id"]: r for r in map(json.loads,
                  (ROOT / "artifacts/expansions.test.jsonl").read_text().splitlines())}
    ids = sorted(qrels)
    qlen = np.array([len(tokenize(queries[q]["text"])) for q in ids])
    hlen = np.array([len(tokenize(expansions[q]["pseudo_document"])) for q in ids])
    strata = [
        ("perfect", [q for q in ids if scores["bm25", q] == 1]),
        ("partial", [q for q in ids if 0 < scores["bm25", q] < 1]),
        ("zero", [q for q in ids if scores["bm25", q] == 0]),
    ]
    stratum_stats = {}
    for name, selected in strata:
        stratum_stats[name] = {"queries": len(selected), "methods": {}}
        for method in ["bm25", "q2doc_n1", "q2doc_n5", "q2doc_n10"]:
            values = np.array([scores[method, q] for q in selected])
            delta = values - np.array([scores["bm25", q] for q in selected])
            stratum_stats[name]["methods"][method] = {
                "ndcg@10": float(values.mean()), "wins": int((delta > 1e-12).sum()),
                "ties": int((abs(delta) <= 1e-12).sum()), "losses": int((delta < -1e-12).sum())}
    stats = {"strata": stratum_stats, "mean_query_terms": float(qlen.mean()),
             "mean_pseudo_terms": float(hlen.mean()),
             "mean_original_token_mass": {str(n): float(np.mean(n * qlen / (n * qlen + hlen)))
                                          for n in [1, 5, 10]},
             "input_sha256": {name: digest(results / name) for name in
                              ["summary.csv", "per_query.csv", "comparisons.json"]},
             "status": "Derived descriptive analysis; strata inspected after the main evaluation."}
    write_json(generated / "report_statistics.json", stats)
    labels = ["BM25", "TF-IDF PRF", "Pseudo only", "$n=1$", "$n=5$", "$n=10$"]
    colors = ["#46647c", "#8f98a2", "#dfaf62", "#5c99b4", "#2c9183", "#7d9668"]
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "ps.fonttype": 42})
    for language in ["en", "zh"]:
        if language == "zh":
            # Matplotlib fonttype=42 needs TrueType outlines; a CFF TTC would
            # produce a PDF font-type mismatch after inclusion by XeLaTeX.
            font = FontProperties(fname="/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf")
            plt.rcParams["font.family"] = ["DejaVu Sans", font.get_name()]
        else:
            plt.rcParams["font.family"] = "DejaVu Sans"
        cn = language == "zh"
        # Main outcome figure: separate scales for head ranking and candidate coverage.
        fig, axes = plt.subplots(1, 2, figsize=(9.5, 2.8), layout="constrained")
        for ax, metric, ylabel in zip(axes, ["ndcg@10", "recall@100"], ["nDCG@10", "Recall@100"]):
            vals = [float(r[metric]) for r in summary]
            ax.bar(range(6), vals, color=colors, width=0.7)
            ax.set_xticks(range(6), labels, rotation=22, ha="right")
            ax.set_ylim(0, 1.04)
            ax.set_ylabel(ylabel)
            for i, value in enumerate(vals):
                ax.text(i, value + 0.016, f"{value:.4f}", ha="center", fontsize=8)
        fig.savefig(figures / f"outcomes_{language}.pdf")
        plt.close(fig)
        # Query risk profiles alongside intervals on paired mean differences.
        fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.0), layout="constrained")
        methods = [r["method"] for r in summary][1:]
        comps = [comparisons[m + "_vs_bm25"] for m in methods]
        y = np.arange(5)
        means = np.array([c["mean_delta"] for c in comps])
        low = np.array([c["ci95_low"] for c in comps])
        high = np.array([c["ci95_high"] for c in comps])
        axes[0].errorbar(means, y, xerr=np.vstack([means - low, high - means]),
                         fmt="o", capsize=3, color="#355e77")
        axes[0].axvline(0, color="#999999", lw=0.8)
        axes[0].set_yticks(y, labels[1:])
        axes[0].invert_yaxis()
        axes[0].set_xlabel("相对 BM25 的 nDCG@10 平均差值及 95% 区间" if cn else
                           "Mean nDCG@10 change vs. BM25 (95% interval)")
        left = np.zeros(5)
        for field, color, name in [("wins", "#2c9183", "提升" if cn else "Win"),
                                    ("ties", "#dde1e4", "持平" if cn else "Tie"),
                                    ("losses", "#c46b53", "退化" if cn else "Loss")]:
            values = np.array([c[field] for c in comps])
            axes[1].barh(y, values, left=left, color=color, label=name, height=.65)
            for i, value in enumerate(values):
                axes[1].text(left[i] + value / 2, i, str(value), ha="center", va="center", fontsize=8)
            left += values
        axes[1].set_yticks(y, labels[1:])
        axes[1].invert_yaxis()
        axes[1].set_xlabel("查询数（共 300 条）" if cn else "Queries (300 total)")
        axes[1].legend(ncol=3, loc="lower center", bbox_to_anchor=(.5, 1.01), frameon=False)
        fig.savefig(figures / f"risk_{language}.pdf")
        plt.close(fig)
        # TeX tables carry all exact rounded values used in the manuscript.
        result_lines = []
        method_labels = {r["method"]: labels[i].replace("$", "") for i, r in enumerate(summary)}
        for r in summary:
            name = method_labels[r["method"]]
            if r["method"].startswith("q2doc"):
                name = "Query2doc " + "$" + name + "$"
            vals = [f"{float(r[k]):.4f}" for k in ["ndcg@10", "mrr@10", "recall@10", "recall@100"]]
            result_lines.append(name + " & " + " & ".join(vals) + r" \\")
        (generated / f"results_{language}.tex").write_text("\n".join(result_lines) + "\n")
        comp_lines = []
        for r in summary[1:]:
            c = comparisons[r["method"] + "_vs_bm25"]
            name = method_labels[r["method"]]
            if r["method"].startswith("q2doc"):
                name = "Query2doc " + "$" + name + "$"
            comp_lines.append(f"{name} & {c['mean_delta']:+.4f} & "
                              f"$[{c['ci95_low']:+.4f}, {c['ci95_high']:+.4f}]$ & "
                              f"{c['wins']} & {c['ties']} & {c['losses']}" + r" \\")
        (generated / f"comparisons_{language}.tex").write_text("\n".join(comp_lines) + "\n")
        stratum_lines = []
        for index, (name, selected) in enumerate(strata):
            text = (["满分", "部分命中", "零分"] if cn else ["Perfect", "Partial", "Zero"])[index]
            st = stratum_stats[name]
            values = [f"{st['methods'][m]['ndcg@10']:.4f}" for m in
                      ["bm25", "q2doc_n1", "q2doc_n5", "q2doc_n10"]]
            stratum_lines.append(f"{text} & {len(selected)} & " + " & ".join(values) + r" \\")
        (generated / f"strata_{language}.tex").write_text("\n".join(stratum_lines) + "\n")
    print("Refreshed bilingual report assets from frozen run outputs.")


if __name__ == "__main__":
    main()
