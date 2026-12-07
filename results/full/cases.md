# 逐查询案例

案例按指定 nDCG 差值排序选取，每类前两条，展示极端变化而非代表性抽样。
伪文档均为本地模型真实输出，仅是检索辅助文本；没有对其事实正确性作自动背书。
相关标注表示可用于支持或反驳论断的证据，检索任务不判断论断真假。

## 扩展收益案例：查询 1099

原查询：Statins decrease blood cholesterol.

生成伪文档：

> Statins are lipid-lowering drugs known to reduce low-density lipoprotein (LDL) cholesterol levels in patients with high cholesterol or cardiovascular disease. Studies have shown consistent reductions of 20% to 30% in LDL cholesterol after statin therapy. These medications work by inhibiting HMG-CoA reductase, an enzyme crucial for cholesterol synthesis. Research supports their efficacy in lowering blood cholesterol, thereby reducing the risk of heart attacks and strokes.

| 方法 | nDCG@10 | 首篇已标注相关文献的名次 |
|---|---:|---:|
| bm25 | 0.5000 | 3 |
| pseudo_only | 0.6309 | 2 |
| q2doc_n1 | 1.0000 | 1 |
| q2doc_n5 | 1.0000 | 1 |
| q2doc_n10 | 1.0000 | 1 |

已标注相关文献：

- [7662206] A Century of Cholesterol and Coronaries: From Plaques to Genes to Statins

bm25 前三篇：

1. [21557614] Pleiotropic effects of statins.（未标注相关）
2. [22420524] Statin use and risk of gallstone disease followed by cholecystectomy.（未标注相关）
3. [7662206] A Century of Cholesterol and Coronaries: From Plaques to Genes to Statins（已标注相关）

q2doc_n1 前三篇：

1. [7662206] A Century of Cholesterol and Coronaries: From Plaques to Genes to Statins（已标注相关）
2. [30981192] How to control residual cardiovascular risk despite statin treatment: focusing on HDL-cholesterol.（未标注相关）
3. [22420524] Statin use and risk of gallstone disease followed by cholecystectomy.（未标注相关）

q2doc_n5 前三篇：

1. [7662206] A Century of Cholesterol and Coronaries: From Plaques to Genes to Statins（已标注相关）
2. [30981192] How to control residual cardiovascular risk despite statin treatment: focusing on HDL-cholesterol.（未标注相关）
3. [21557614] Pleiotropic effects of statins.（未标注相关）

这一案例只直接支持排序变化的观察；生成内容是否改变科学含义，需要结合原摘要人工核查。

## 扩展收益案例：查询 1370

原查询：Vitamin D deficiency is unrelated to birth weight.

生成伪文档：

> Vitamin D insufficiency during pregnancy has been linked to lower birth weights in infants. Studies suggest that adequate maternal vitamin D levels are crucial for fetal growth and development. Research indicates that insufficient vitamin D may impair placental function and lead to reduced fetal growth. Therefore, maintaining optimal vitamin D status throughout pregnancy is essential for ensuring healthy birth outcomes.

| 方法 | nDCG@10 | 首篇已标注相关文献的名次 |
|---|---:|---:|
| bm25 | 0.5000 | 3 |
| pseudo_only | 1.0000 | 1 |
| q2doc_n1 | 1.0000 | 1 |
| q2doc_n5 | 1.0000 | 1 |
| q2doc_n10 | 1.0000 | 1 |

已标注相关文献：

- [2425364] Association between maternal serum 25-hydroxyvitamin D level and pregnancy and neonatal outcomes: systematic review and meta-analysis of observational studies.

bm25 前三篇：

1. [23267371] Vitamin D: The "sunshine" vitamin.（未标注相关）
2. [30720103] Vitamin D status: measurement, interpretation, and clinical application.（未标注相关）
3. [2425364] Association between maternal serum 25-hydroxyvitamin D level and pregnancy and neonatal outcomes: systematic review and meta-analysis of observational studies.（已标注相关）

q2doc_n1 前三篇：

1. [2425364] Association between maternal serum 25-hydroxyvitamin D level and pregnancy and neonatal outcomes: systematic review and meta-analysis of observational studies.（已标注相关）
2. [23267371] Vitamin D: The "sunshine" vitamin.（未标注相关）
3. [30720103] Vitamin D status: measurement, interpretation, and clinical application.（未标注相关）

q2doc_n5 前三篇：

1. [2425364] Association between maternal serum 25-hydroxyvitamin D level and pregnancy and neonatal outcomes: systematic review and meta-analysis of observational studies.（已标注相关）
2. [23267371] Vitamin D: The "sunshine" vitamin.（未标注相关）
3. [30720103] Vitamin D status: measurement, interpretation, and clinical application.（未标注相关）

这一案例只直接支持排序变化的观察；生成内容是否改变科学含义，需要结合原摘要人工核查。

## 扩展退化案例：查询 198

原查询：CCL19 is absent within dLNs.

生成伪文档：

> CCL19 expression is undetectable in de novo lymph nodes (dLNs), suggesting its role in immune response modulation may be limited.

| 方法 | nDCG@10 | 首篇已标注相关文献的名次 |
|---|---:|---:|
| bm25 | 1.0000 | 1 |
| pseudo_only | 0.0000 | 93 |
| q2doc_n1 | 0.3155 | 8 |
| q2doc_n5 | 0.5000 | 3 |
| q2doc_n10 | 0.6309 | 2 |

已标注相关文献：

- [2177022] Immobilized chemokine fields and soluble chemokine gradients cooperatively shape migration patterns of dendritic cells.

bm25 前三篇：

1. [2177022] Immobilized chemokine fields and soluble chemokine gradients cooperatively shape migration patterns of dendritic cells.（已标注相关）
2. [40590358] The sphingosine-1-phosphate receptor agonist FTY720 modulates dendritic cell trafficking in vivo.（未标注相关）
3. [13778710] Chemokine-like receptor 1 (CMKLR1) and chemokine (C-C motif) receptor-like 2 (CCRL2); two multifunctional receptors with unusual properties.（未标注相关）

q2doc_n1 前三篇：

1. [40590358] The sphingosine-1-phosphate receptor agonist FTY720 modulates dendritic cell trafficking in vivo.（未标注相关）
2. [20148808] Microbiome-driven allergic lung inflammation is ameliorated by short-chain fatty acids（未标注相关）
3. [13778710] Chemokine-like receptor 1 (CMKLR1) and chemokine (C-C motif) receptor-like 2 (CCRL2); two multifunctional receptors with unusual properties.（未标注相关）

q2doc_n5 前三篇：

1. [40590358] The sphingosine-1-phosphate receptor agonist FTY720 modulates dendritic cell trafficking in vivo.（未标注相关）
2. [13778710] Chemokine-like receptor 1 (CMKLR1) and chemokine (C-C motif) receptor-like 2 (CCRL2); two multifunctional receptors with unusual properties.（未标注相关）
3. [2177022] Immobilized chemokine fields and soluble chemokine gradients cooperatively shape migration patterns of dendritic cells.（已标注相关）

这一案例只直接支持排序变化的观察；生成内容是否改变科学含义，需要结合原摘要人工核查。

## 扩展退化案例：查询 1303

原查询：Tirasemtiv has no effect on fast-twitch muscle.

生成伪文档：

> Tirasemtiv, an AMPK activator, does not alter fast-twitch muscle fiber composition in humans undergoing exercise training. The study found no significant differences in myosin heavy chain distribution between groups treated with tirasemtiv versus placebo. These findings suggest that tirasemtiv primarily affects slow-twitch fibers rather than altering fast-twitch muscle properties.

| 方法 | nDCG@10 | 首篇已标注相关文献的名次 |
|---|---:|---:|
| bm25 | 1.0000 | 1 |
| pseudo_only | 0.5000 | 3 |
| q2doc_n1 | 0.6309 | 2 |
| q2doc_n5 | 0.6309 | 2 |
| q2doc_n10 | 0.6309 | 2 |

已标注相关文献：

- [12631697] Activation of fast skeletal muscle troponin as a potential therapeutic approach for treating neuromuscular diseases

bm25 前三篇：

1. [12631697] Activation of fast skeletal muscle troponin as a potential therapeutic approach for treating neuromuscular diseases（已标注相关）
2. [40631095] The Combination of Exercise and Respiratory Training Improves Respiratory Muscle Function in Pulmonary Hypertension（未标注相关）
3. [43048059] Hydrogen sulfide interacts with nitric oxide in the heart: possible involvement of nitroxyl.（未标注相关）

q2doc_n1 前三篇：

1. [40631095] The Combination of Exercise and Respiratory Training Improves Respiratory Muscle Function in Pulmonary Hypertension（未标注相关）
2. [12631697] Activation of fast skeletal muscle troponin as a potential therapeutic approach for treating neuromuscular diseases（已标注相关）
3. [43566999] Exercise blood flow patterns within and among rat muscles after training.（未标注相关）

q2doc_n5 前三篇：

1. [40631095] The Combination of Exercise and Respiratory Training Improves Respiratory Muscle Function in Pulmonary Hypertension（未标注相关）
2. [12631697] Activation of fast skeletal muscle troponin as a potential therapeutic approach for treating neuromuscular diseases（已标注相关）
3. [43566999] Exercise blood flow patterns within and among rat muscles after training.（未标注相关）

这一案例只直接支持排序变化的观察；生成内容是否改变科学含义，需要结合原摘要人工核查。

## 提高原查询权重的案例：查询 859

原查询：Normal expression of RUNX1 has tumor-promoting effects.

生成伪文档：

> RUNX1 protein expression correlates with poor prognosis in cancer patients; its overexpression promotes cell proliferation and invasion, suggesting potential as a therapeutic target.

| 方法 | nDCG@10 | 首篇已标注相关文献的名次 |
|---|---:|---:|
| bm25 | 0.6309 | 2 |
| pseudo_only | 0.0000 | >100 |
| q2doc_n1 | 0.0000 | 27 |
| q2doc_n5 | 0.6309 | 2 |
| q2doc_n10 | 0.6309 | 2 |

已标注相关文献：

- [1982286] Reverse engineering of TLX oncogenic transcriptional networks identifies RUNX1 as tumor suppressor in T-ALL

bm25 前三篇：

1. [22049489] The long non-coding RNA H19-derived miR-675 modulates human gastric cancer cell proliferation by targeting tumor suppressor RUNX1.（未标注相关）
2. [1982286] Reverse engineering of TLX oncogenic transcriptional networks identifies RUNX1 as tumor suppressor in T-ALL（已标注相关）
3. [13007205] Intrinsic genetic characteristics determine tumor-modifying capacity of fibroblasts: matrix metalloproteinase-3 5A/5A genotype enhances breast cancer cell invasion（未标注相关）

q2doc_n1 前三篇：

1. [22049489] The long non-coding RNA H19-derived miR-675 modulates human gastric cancer cell proliferation by targeting tumor suppressor RUNX1.（未标注相关）
2. [7795952] Fascin protein is critical for transforming growth factor β protein-induced invasion and filopodia formation in spindle-shaped tumor cells.（未标注相关）
3. [4889228] Loss of TDP43 inhibits progression of triple-negative breast cancer in coordination with SRSF3（未标注相关）

q2doc_n5 前三篇：

1. [22049489] The long non-coding RNA H19-derived miR-675 modulates human gastric cancer cell proliferation by targeting tumor suppressor RUNX1.（未标注相关）
2. [1982286] Reverse engineering of TLX oncogenic transcriptional networks identifies RUNX1 as tumor suppressor in T-ALL（已标注相关）
3. [13007205] Intrinsic genetic characteristics determine tumor-modifying capacity of fibroblasts: matrix metalloproteinase-3 5A/5A genotype enhances breast cancer cell invasion（未标注相关）

这一案例只直接支持排序变化的观察；生成内容是否改变科学含义，需要结合原摘要人工核查。

## 提高原查询权重的案例：查询 1202

原查询：The center of the granuloma in an immune cell induces a pro-inflammatory immune response.

生成伪文档：

> The central core within a granuloma, a cluster of immune cells, serves as a potent antigen-presenting site, triggering a robust inflammatory reaction by activating dendritic cells and macrophages, thereby amplifying the initial immune response.

| 方法 | nDCG@10 | 首篇已标注相关文献的名次 |
|---|---:|---:|
| bm25 | 1.0000 | 1 |
| pseudo_only | 0.0000 | 77 |
| q2doc_n1 | 0.3869 | 5 |
| q2doc_n5 | 1.0000 | 1 |
| q2doc_n10 | 1.0000 | 1 |

已标注相关文献：

- [3475317] Inflammatory signaling in human Tuberculosis granulomas is spatially organized

bm25 前三篇：

1. [3475317] Inflammatory signaling in human Tuberculosis granulomas is spatially organized（已标注相关）
2. [29509926] High-Density Lipoproteins Exert Pro-inflammatory Effects on Macrophages via Passive Cholesterol Depletion and PKC-NF-κB/STAT1-IRF1 Signaling.（未标注相关）
3. [24707550] A systemic granulomatous response to Schistosoma mansoni eggs alters responsiveness of bone-marrow-derived macrophages to Toll-like receptor agonists.（未标注相关）

q2doc_n1 前三篇：

1. [34615397] Human tuberculous granulomas induce peripheral lymphoid follicle-like structures to orchestrate local host defence in the lung.（未标注相关）
2. [24707550] A systemic granulomatous response to Schistosoma mansoni eggs alters responsiveness of bone-marrow-derived macrophages to Toll-like receptor agonists.（未标注相关）
3. [4380287] Response to self antigen imprints regulatory memory in tissues（未标注相关）

q2doc_n5 前三篇：

1. [3475317] Inflammatory signaling in human Tuberculosis granulomas is spatially organized（已标注相关）
2. [34615397] Human tuberculous granulomas induce peripheral lymphoid follicle-like structures to orchestrate local host defence in the lung.（未标注相关）
3. [24707550] A systemic granulomatous response to Schistosoma mansoni eggs alters responsiveness of bone-marrow-derived macrophages to Toll-like receptor agonists.（未标注相关）

这一案例只直接支持排序变化的观察；生成内容是否改变科学含义，需要结合原摘要人工核查。

