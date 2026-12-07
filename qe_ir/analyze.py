"""Create exportable plots, cases, and a factual Chinese experiment record."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .data import load
from .experiment import read_expansions


def read_csv(path):
    with Path(path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read_runs(path):
    runs = {}
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            qid, _, did, _, _, _ = line.split()
            runs.setdefault(qid, []).append(did)
    return runs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", default="results/full")
    p.add_argument("--data", default="data/scifact")
    p.add_argument("--expansions", default="artifacts/expansions.test.jsonl")
    args = p.parse_args()
    root = Path(args.results)
    summary = read_csv(root / "summary.csv")
    per_query = read_csv(root / "per_query.csv")
    manifest = json.loads((root / "manifest.json").read_text())
    comparisons = json.loads((root / "comparisons.json").read_text())
    corpus, queries, qrels = load(args.data, manifest["split"])
    ids = manifest["query_ids"]
    expansions = read_expansions(args.expansions, queries, ids)
    scores = {(r["method"], r["query_id"]): float(r["ndcg@10"]) for r in per_query}
    methods = [r["method"] for r in summary]
    runs = {m: read_runs(root / f"{m}.trec") for m in methods}
    deltas = np.array([scores["q2doc_n5", q] - scores["bm25", q] for q in ids])
    labels = ["BM25", "TF-IDF PRF", "Pseudo only", "Q2doc n=1", "Q2doc n=5", "Q2doc n=10"]
    colors = ["#4c647a", "#8c96a0", "#e6b66d", "#5b9cbe", "#2a9d8f", "#7a9b63"]
    with plt.rc_context({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False}):
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.7), layout="constrained")
        ndcg = [float(r["ndcg@10"]) for r in summary]
        axes[0].bar(range(len(methods)), ndcg, color=colors)
        axes[0].set_xticks(range(len(methods)), labels, rotation=40, ha="right")
        axes[0].set_ylim(0, 1)
        axes[0].set_ylabel("nDCG@10")
        axes[0].set_title(f"SciFact: {len(ids)} queries, {len(corpus):,} abstracts")
        for i, y in enumerate(ndcg):
            axes[0].text(i, y + 0.014, f"{y:.4f}", ha="center", fontsize=9)
        axes[1].hist(deltas, bins=np.linspace(-1, 1, 25), color=colors[4], edgecolor="white")
        axes[1].axvline(0, color="#333333", linewidth=1)
        axes[1].set_xlabel("Per-query nDCG@10 change")
        axes[1].set_ylabel("Number of queries")
        axes[1].set_title("Q2doc n=5 minus BM25")
        comp = comparisons["q2doc_n5_vs_bm25"]
        axes[1].text(0.03, 0.96, f"Win / Tie / Loss: {comp['wins']} / {comp['ties']} / {comp['losses']}",
                     transform=axes[1].transAxes, va="top", fontsize=9)
        for i, r in enumerate(summary):
            axes[2].scatter(float(r["recall@100"]), float(r["ndcg@10"]), color=colors[i], s=65)
            offset = {4: (-12, 18), 5: (14, -22)}.get(i, (6, 8))
            axes[2].annotate(labels[i], (float(r["recall@100"]), float(r["ndcg@10"])),
                             xytext=offset, textcoords="offset points", fontsize=8,
                             ha="right" if i == 4 else "left",
                             arrowprops={"arrowstyle": "-", "color": "#777777", "lw": 0.6}
                             if i in (4, 5) else None)
        axes[2].set_xlabel("Recall@100")
        axes[2].set_ylabel("nDCG@10")
        axes[2].set_title("Recall and head-ranking tradeoff")
        axes[2].margins(x=0.5, y=0.2)
        fig.savefig(root / "metrics.png", dpi=180)
        fig.savefig(root / "metrics.pdf")
        plt.close(fig)

    def first_relevant(method, qid):
        return next((str(i) for i, d in enumerate(runs[method][qid], 1) if d in qrels[qid]), ">100")

    selected = []
    for kind, ordered in [
        ("扩展收益案例", sorted(ids, key=lambda q: (-(scores["q2doc_n5", q] - scores["bm25", q]), q))),
        ("扩展退化案例", sorted(ids, key=lambda q: (scores["q2doc_n5", q] - scores["bm25", q], q))),
        ("提高原查询权重的案例", sorted(ids, key=lambda q: (-(scores["q2doc_n5", q] - scores["q2doc_n1", q]), q))),
    ]:
        for qid in ordered[:2]:
            selected.append((kind, qid))
    cases = ["# 逐查询案例\n", "案例按指定 nDCG 差值排序选取，每类前两条，展示极端变化而非代表性抽样。",
             "伪文档均为本地模型真实输出，仅是检索辅助文本；没有对其事实正确性作自动背书。",
             "相关标注表示可用于支持或反驳论断的证据，检索任务不判断论断真假。\n"]
    for kind, qid in selected:
        cases += [f"## {kind}：查询 {qid}\n", f"原查询：{queries[qid]['text']}\n",
                  "生成伪文档：\n", "> " + expansions[qid]["pseudo_document"].replace("\n", "\n> ") + "\n",
                  "| 方法 | nDCG@10 | 首篇已标注相关文献的名次 |",
                  "|---|---:|---:|"]
        for method in ("bm25", "pseudo_only", "q2doc_n1", "q2doc_n5", "q2doc_n10"):
            cases.append(f"| {method} | {scores[method, qid]:.4f} | {first_relevant(method, qid)} |")
        cases.append("\n已标注相关文献：\n")
        for did in sorted(qrels[qid]):
            cases.append(f"- [{did}] {corpus[did]['title']}")
        for method in ("bm25", "q2doc_n1", "q2doc_n5"):
            cases.append(f"\n{method} 前三篇：\n")
            for i, did in enumerate(runs[method][qid][:3], 1):
                label = "已标注相关" if did in qrels[qid] else "未标注相关"
                cases.append(f"{i}. [{did}] {corpus[did]['title']}（{label}）")
        cases.append("\n这一案例只直接支持排序变化的观察；生成内容是否改变科学含义，需要结合原摘要人工核查。\n")
    (root / "cases.md").write_text("\n".join(cases) + "\n", encoding="utf-8")

    primary = comparisons["q2doc_n5_vs_bm25"]
    weight = comparisons["q2doc_n5_vs_q2doc_n1"]
    if primary["ci95_low"] > 0:
        finding = "在当前模型、提示和检索设置下，主方法的平均 nDCG@10 高于原查询基线，配对区间未跨零。"
    elif primary["ci95_high"] < 0:
        finding = "在当前模型、提示和检索设置下，主方法的平均 nDCG@10 低于原查询基线，配对区间未跨零。"
    else:
        finding = "主方法与原查询基线的平均差值区间包含零，本实验不足以确认其平均改善。"
    if weight["mean_delta"] > 0:
        weight_finding = ("从 n=1 提高到 n=5 后平均指标上升。" +
                          ("其差值区间包含零，尚不足以确认 n=5 相对 n=1 的平均改善。"
                           if weight["ci95_low"] <= 0 <= weight["ci95_high"] else
                           "仍需结合区间和退化查询数判断这一观察的稳定性与适用范围。"))
    else:
        weight_finding = "从 n=1 提高到 n=5 后平均指标没有上升，因此本次实验不支持仅靠提高原查询权重就能改善平均效果。"
    truncated = sum(expansions[q].get("hit_token_limit", False) for q in ids)
    tokens = [expansions[q].get("generated_tokens", 0) for q in ids]
    report = ["# SciFact 生成式查询扩展实验记录\n",
              "由 `python -m qe_ir.analyze` 从实际运行文件自动生成；方法定义和复现步骤见项目 README。\n",
              f"使用 {len(corpus):,} 篇文献和 {len(ids)} 条 {manifest['split']} 查询。所有方法使用同一语料、分词和索引。",
              "主比较预设为 q2doc_n5 对 BM25，主指标为 nDCG@10；所有数值均为 0–1 标度。\n",
              "| 方法 | nDCG@10 | MRR@10 | Recall@10 | Recall@100 | 平均检索 ms |",
              "|---|---:|---:|---:|---:|---:|"]
    for r in summary:
        report.append(f"| {r['method']} | {float(r['ndcg@10']):.4f} | {float(r['mrr@10']):.4f} | "
                      f"{float(r['recall@10']):.4f} | {float(r['recall@100']):.4f} | {float(r['mean_search_ms']):.2f} |")
    report += ["\n## 配对变化\n",
               finding, weight_finding + "\n",
               f"n=5 相对 BM25 的平均 nDCG@10 差值为 {primary['mean_delta']:+.4f}，"
               f"配对查询 bootstrap 95% 区间为 [{primary['ci95_low']:+.4f}, {primary['ci95_high']:+.4f}]。",
               f"提升 / 持平 / 退化查询数：{primary['wins']} / {primary['ties']} / {primary['losses']}。\n",
               f"n=5 相对 n=1 的平均差值为 {weight['mean_delta']:+.4f}，95% 区间为 "
               f"[{weight['ci95_low']:+.4f}, {weight['ci95_high']:+.4f}]；"
               f"提升 / 持平 / 退化：{weight['wins']} / {weight['ties']} / {weight['losses']}。\n",
               "区间来自 10,000 次按查询配对重采样，seed=42；它只量化当前查询样本上的波动，"
               "不覆盖模型、提示、数据集变动的不确定性。相近或相关论断可能违反查询独立假设。",
               "n=0/1/10 和其他对比为探索性消融，未作多重比较校正，不能根据最高测试分数宣称参数最优。\n",
               "## 生成记录与耗时口径\n",
               f"生成 token 均值 {np.mean(tokens):.1f}；{truncated}/{len(ids)} 条达到 128-token 上限。"
               "达到上限的原始输出仍参与实验，未按检索效果筛除或改写。",
               "检索耗时不含建索引、加载模型或生成。PRF 耗时包含首次检索；共享机器负载和分词缓存会影响测量。"]
    meta_path = Path(args.expansions).with_suffix(".meta.json")
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
        generation_s = sum(s["generation_seconds"] for s in meta["sessions"])
        generation_n = sum(s["generated_queries"] for s in meta["sessions"])
        report.append(f"生成会话记录共 {generation_n} 条，批量生成用时 {generation_s:.2f} s "
                      f"（摊销 {generation_s / generation_n:.3f} s/条）。这不是单请求延迟，不含下载、加载和文本预处理。")
    report += ["\n## 可解释范围\n",
               "这是本地小模型、零样本提示、线性查询词频 BM25 的实验，不是原 Query2doc 论文数值的严格复现。",
               "`pseudo_only` 是词项检索消融，不是 HyDE。未实现稠密编码路线，不能据此比较 HyDE 和 Query2doc 的优劣。",
               "生成阶段没有提供目标文献或相关性标签；无法排除公开基准进入生成模型预训练数据的可能性。",
               "SciFact 的正反论断证据都可能相关。未标注文献在指标计算时按不相关处理，不代表已经人工证明不相关。\n",
               "![实验指标与逐查询变化](metrics.png)\n", "具体查询及排序见 [cases.md](cases.md)。"]
    (root / "experiment_notes.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Wrote plots, cases and experiment_notes.md in {root}")


if __name__ == "__main__":
    main()
