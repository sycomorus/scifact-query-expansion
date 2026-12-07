"""Derive presentation figures and values from the frozen experiment."""
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
INK, TEAL, MUTED, RUST = "#17394D", "#228578", "#71818D", "#C16C52"


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    figures, generated = HERE / "figures", HERE / "generated"
    figures.mkdir(parents=True, exist_ok=True)
    generated.mkdir(parents=True, exist_ok=True)
    results = ROOT / "results/full"
    summary = read_csv(results / "summary.csv")
    methods = {r["method"]: r for r in summary}
    comp = json.loads((results / "comparisons.json").read_text())
    strata = json.loads((ROOT / "reports/generated/report_statistics.json").read_text())["strata"]
    meta = json.loads((ROOT / "artifacts/expansions.test.meta.json").read_text())
    primary, weight = comp["q2doc_n5_vs_bm25"], comp["q2doc_n5_vs_q2doc_n1"]
    values = {
        "BMScore": f"{float(methods['bm25']['ndcg@10']):.4f}",
        "MainScore": f"{float(methods['q2doc_n5']['ndcg@10']):.4f}",
        "MainDelta": f"{primary['mean_delta']:+.4f}",
        "PrimaryLow": f"{primary['ci95_low']:.4f}",
        "PrimaryHigh": f"{primary['ci95_high']:.4f}",
        "WeightDelta": f"{weight['mean_delta']:+.4f}",
        "WeightLow": f"{weight['ci95_low']:.4f}",
        "WeightHigh": f"{weight['ci95_high']:.4f}",
        "NOneRecall": f"{float(methods['q2doc_n1']['recall@100']):.4f}",
        "NFiveRecall": f"{float(methods['q2doc_n5']['recall@100']):.4f}",
        "MainWin": str(primary["wins"]), "MainTie": str(primary["ties"]),
        "MainLoss": str(primary["losses"]),
        "GenerationSeconds": f"{sum(s['generation_seconds'] for s in meta['sessions']):.1f}",
        "PerfectCount": str(strata["perfect"]["queries"]),
        "ZeroCount": str(strata["zero"]["queries"]),
    }
    for n in [1, 5, 10]:
        values[f"PerfectLoss{n}"] = str(strata["perfect"]["methods"][f"q2doc_n{n}"]["losses"])
        values[f"ZeroRecovery{n}"] = str(strata["zero"]["methods"][f"q2doc_n{n}"]["wins"])
    # TeX control sequences cannot contain digits.
    names = {1: "One", 5: "Five", 10: "Ten"}
    macro_lines = []
    for name, value in values.items():
        for n, word in names.items():
            if name in (f"PerfectLoss{n}", f"ZeroRecovery{n}"):
                name = name.removesuffix(str(n)) + word
        macro_lines.append(f"\\newcommand{{\\{name}}}{{{value}}}")
    (generated / "values.tex").write_text("\n".join(macro_lines) + "\n")
    table = []
    labels = ["BM25", "TF-IDF PRF", "Pseudo only", "$n=1$", "$n=5$", "$n=10$"]
    for label, row in zip(labels, summary):
        table.append(label + " & " + " & ".join(f"{float(row[m]):.4f}" for m in
                     ["ndcg@10", "mrr@10", "recall@10", "recall@100"]) + r" \\")
    (generated / "full_results.tex").write_text("\n".join(table) + "\n")
    cases = {}
    for qid, did in [("1099", "7662206"), ("198", "2177022")]:
        cases[qid] = {"evidence_id": did, "ranks": {}}
        for method in ["bm25", "q2doc_n1", "q2doc_n5", "q2doc_n10"]:
            with (results / f"{method}.trec").open() as f:
                for line in f:
                    query_id, _, document_id, rank, _, _ = line.split()
                    if query_id == qid and document_id == did:
                        cases[qid]["ranks"][method] = int(rank)
                        break
        if len(cases[qid]["ranks"]) != 4:
            raise ValueError(f"Evidence document missing in case {qid}")
    inputs = [results / "summary.csv", results / "comparisons.json",
              ROOT / "reports/generated/report_statistics.json", ROOT / "artifacts/expansions.test.meta.json"]
    provenance = {"input_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in inputs},
                  "values": values, "cases": cases,
                  "main_slides": 12, "backup_slides": 2,
                  "timing_seconds": [20, 45, 55, 65, 50, 60, 50, 50, 65, 55, 45, 40],
                  "strata_note": "Post-hoc groups use baseline judgments; descriptive only."}
    (generated / "presentation_data.json").write_text(json.dumps(provenance, indent=2) + "\n")
    plt.rcParams.update({"font.family": ["DejaVu Sans", "Droid Sans Fallback"],
                         "font.size": 12, "text.color": INK, "axes.labelcolor": INK,
                         "xtick.color": INK, "ytick.color": MUTED,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42, "axes.edgecolor": "#CCD5DB"})
    fig, ax = plt.subplots(figsize=(6.5, 1.98), layout="constrained")
    scores = [float(row["ndcg@10"]) for row in summary]
    ax.bar(range(6), scores, width=.58,
           color=[INK, "#A8B4BE", "#D5AB6A", "#89BDB2", TEAL, "#89BDB2"])
    ax.set_xticks(range(6), ["BM25", "反馈 PRF", "仅伪文档", "$n=1$", "$n=5$", "$n=10$"])
    ax.tick_params(axis="both", length=0, pad=6)
    ax.set_ylim(0, .81)
    ax.set_yticks([0, .2, .4, .6, .8])
    ax.set_ylabel("nDCG@10", fontsize=11)
    ax.spines["left"].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#EDF1F4", lw=.7)
    for i, score in enumerate(scores):
        ax.text(i, score+.014, f"{score:.4f}", ha="center", va="bottom", fontsize=12,
                color=TEAL if i == 4 else INK, fontweight="bold" if i == 4 else "normal")
    fig.savefig(figures / "main_results.pdf", transparent=True)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(3.9, 1.55), layout="constrained")
    lo, hi, mean = weight["ci95_low"], weight["ci95_high"], weight["mean_delta"]
    ax.axvline(0, ymin=.1, ymax=.85, linestyle="--", color=MUTED, lw=1)
    ax.errorbar(mean, .5, xerr=[[mean-lo], [hi-mean]], fmt="o", markersize=8, capsize=7,
                color=TEAL, lw=2)
    ax.text(mean, .75, f"{mean:+.4f}", ha="center", fontsize=17, color=TEAL, fontweight="bold")
    for x in [lo, hi]:
        ax.text(x, .18, f"{x:+.4f}", ha="center", fontsize=12)
    ax.text(0, .02, "0", ha="center", fontsize=11, color=MUTED)
    ax.set_xlim(-.0095, .034)
    ax.set_ylim(-.08, 1)
    ax.axis("off")
    fig.savefig(figures / "weight_interval.pdf", transparent=True)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(6.5, 2.2), layout="constrained")
    chosen = [comp[f"q2doc_n{n}_vs_bm25"] for n in [1, 5, 10]]
    left = np.zeros(3)
    for field, color, label in [("wins", TEAL, "提升"), ("ties", "#E3E8EC", "持平"),
                                 ("losses", RUST, "退化")]:
        vals = np.array([row[field] for row in chosen])
        ax.barh(range(3), vals, left=left, color=color, height=.57, label=label)
        for i, number in enumerate(vals):
            ax.text(left[i]+number/2, i, str(number), ha="center", va="center", fontsize=13,
                    color=INK if field == "ties" else "white")
        left += vals
    ax.set_yticks(range(3), ["$n=1$", "$n=5$", "$n=10$"])
    ax.invert_yaxis()
    ax.set_xlim(0, 300)
    ax.set_xticks([0, 100, 200, 300])
    ax.tick_params(axis="both", length=0, pad=6)
    ax.spines["left"].set_visible(False)
    ax.legend(ncol=3, frameon=False, loc="lower center", bbox_to_anchor=(.55, 1),
              handlelength=1.3, columnspacing=1.7)
    fig.savefig(figures / "query_outcomes.pdf", transparent=True)
    plt.close(fig)
    print("Built presentation figures, values and provenance from the frozen experiment.")


if __name__ == "__main__":
    main()
