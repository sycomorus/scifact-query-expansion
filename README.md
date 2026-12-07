# 科学论断的证据文献检索：伪文档查询扩展与查询漂移

本项目延续课程前期对 HyDE、Query2doc 的阅读，研究一个具体问题：**面对科学论断，生成一段假想科学摘要，能否帮助 BM25 找到支持或反驳该论断的真实文献？提高原查询权重，能否减少扩展导致的退化？**

输入是英文科学论断和固定文献库，输出是排序后的真实文献。作业实现的是信息检索；不训练事实判别器，也不把生成文本作为证据答案。

GitHub 仓库：[sycomorus/scifact-query-expansion](https://github.com/sycomorus/scifact-query-expansion)（公开，无需登录即可访问）。

中英文课程项目报告采用 ACM SIGIR 常用的 `acmart/sigconf` 双栏版式：

- [中文版 PDF（7 页）](output/project_report_zh.pdf)
- [英文版 PDF（8 页）](output/project_report_en.pdf)
- [可编辑 LaTeX 源码包](output/report_sources.zip)
- [报告编译与证据说明](reports/README.txt)

在项目根目录执行 `bash build_reports.sh` 可重新编译两版并检查均不少于 6 页。表格和图的生成输入来自已保存的真实实验，不需要为编译报告重新调用模型。

约 10 分钟的中文展示使用 Beamer + LaTeX 制作，16:9，12 页主讲 + 2 页备份：

- [展示 PDF](output/query_expansion_presentation.pdf)
- [页面总览](output/presentation_overview.png)
- [展示源码包](output/presentation_sources.zip)
- [建议节奏与编译说明](presentation/README.md)

执行 `bash build_presentation.sh` 可重新编译展示；已附矢量图和数据宏，无需模型或 GPU。

## 选题理由与边界

阅读报告已经讨论了词汇不匹配、伪文档、原查询与扩展的权重平衡，以及 SciFact 上领域迁移的正负收益。因此，本项目选择 Query2doc 的稀疏检索路线，将报告中的机制分析变成一个可以运行、可以观察失败案例的实验。

SciFact 同时满足三个条件：有公开文献和相关性标注；包含专业词汇与科学论断，适合研究表达差异和主题漂移；规模小，可以在普通 CPU 上复现全部检索实验。生成阶段使用本地开放权重模型，无需付费 API。

本项目使用 Qwen2.5-1.5B-Instruct、零样本提示和自行实现的 BM25。原 Query2doc 使用的生成器、少样本提示和检索实现不同，**不能将这里的分数称为原论文的严格复现**。本项目没有实现 HyDE 的向量检索路线；`pseudo_only` 是 BM25 的输入消融，不是 HyDE。

## 数据集与来源

使用 [BEIR 官方提供的 SciFact](https://github.com/beir-cellar/beir/wiki/Datasets-available)，下载地址：

<https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip>

| 内容 | 实际下载后核对的数量 |
|---|---:|
| 文献（标题与摘要） | 5,183 |
| 查询文件中的论断 | 1,109 |
| BEIR train 查询 | 809 |
| BEIR test 查询 | 300 |
| test 正相关文献标注 | 339 |

正式实验用完整文献库和全部 300 条 test 查询，不截取文献候选集。train 一并下载供后续扩展，本次没有用于训练、提示示例或调参。BEIR 的 test 是检索评测划分，不等同于原 SciFact 隐藏标签的 test。

下载脚本验证官方 MD5 `5f7d1de60b170fc8027bb7898e2efca1`，生成 `data/manifest.json`，记录来源、时间、数量和各文件 SHA-256。脚本还检查重复 ID、标注文献是否存在及 train/test 查询 ID 是否重叠。

原始数据作者为 Wadden 等，见 [SciFact 仓库](https://github.com/allenai/scifact) 和论文 [Fact or Fiction: Verifying Scientific Claims](https://aclanthology.org/2020.emnlp-main.609/)。[上游许可说明](https://github.com/allenai/scifact/blob/master/LICENSE.md)区分：论断及证据标注为 CC BY 4.0，文献摘要为 ODC-By 1.0；使用和分发时应保留相应归属。BEIR 论文为 [BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models](https://arxiv.org/abs/2104.08663)。

## 实验设计

所有方法共享同一份语料、文档文本（标题 + 摘要）、分词器和索引。`protocol.json` 记录生成式实验前固定的设置。

| 方法名 | 查询表示 | 目的 |
|---|---|---|
| `bm25` | 原查询 q | 原始检索基线 |
| `prf_tfidf` | q + 首轮结果的加权扩展词 | 传统伪相关反馈对照 |
| `pseudo_only` | 仅伪文档 h | 检查丢弃原查询的影响 |
| `q2doc_n1` | q + h | 直接拼接 |
| `q2doc_n5` | 5q + h | 预设主方法，参考阅读论文的重复次数 |
| `q2doc_n10` | 10q + h | 更强保留原查询的消融 |

BM25 文档端使用：

```text
IDF(t) = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))
BM25(q,d) = sum_t qtf(t,q) * IDF(t) * tf(t,d)*(k1+1)
                         / (tf(t,d) + k1*(1-b+b*|d|/avgdl))
k1 = 1.2, b = 0.75
```

查询词频 `qtf` 为线性权重，重复词不会去重或饱和。因此可以严格验证 `s(nq+h,d) = n*s(q,d)+s(h,d)`，原查询重复确实影响与伪文档的相对权重。只重复原查询而不加 h，原查询排序不会改变。

预处理为小写、正则 `[a-z0-9]+`、固定英文停用词表及 NLTK Porter stemming。`no`、`not` 等否定词保留。停用词表直接包含在代码中，不需要下载 NLTK 语料。词干化会影响专业实体和词形，本项目不声称与 Lucene/Pyserini 默认分词一致。

PRF 是简单 TF-IDF 反馈，**不是 RM3**：取首轮前 3 篇正分文献，每篇以相对词频乘语料 IDF 贡献新词，排除原查询词，取前 10 个词；新词权重总量为原查询 token 数的 0.5 倍。它只用未标注的首轮文献，没有使用相关性标签。

主比较在生成结果产生前设为 `q2doc_n5` 对 `bm25`，主指标为 nDCG@10。其他指标为 MRR@10、Recall@10、Recall@100。所有分数以 0–1 表示，并对全部查询宏平均；nDCG 使用 `2^rel - 1`，当前数据是二元标注。

除均值外，保存每条查询的指标，统计 nDCG 提升/持平/退化数量，并使用 seed=42 的 10,000 次查询配对 bootstrap 估计平均差值的 95% 区间。相似论断可能相互依赖，区间不覆盖提示或模型变化带来的不确定性。n=0/1/10 等次级比较用于探索，未作多重比较校正，也不按最高测试分数挑选“最优”参数。

## 本地生成器

使用 [Qwen/Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct)，固定 revision：

```text
989aa7980e4cf806f80c7fef2b1adb7bc71aa306
```

模型文件约 3.1 GB，下载至 `models/`，依据该 revision 的 Git blob / LFS 哈希校验。模型的 Apache-2.0 许可随模型下载。生成设置：greedy、batch=8、最多 128 个新 token、seed=42；CUDA 使用 float16，CPU 使用 float32。自动选择空闲显存最多的可见 GPU，也可用 `--device cpu` 或 `--device cuda:0` 指定。检索本身不依赖 PyTorch 或 GPU。

提示要求围绕论断生成 60–90 词的假想科学摘要，保留实体和主题，补充专业术语，不编造作者、论文标题、引用或数值结果。完整提示在 `qe_ir/generate.py`，并写入输出元数据。该要求不能保证输出事实正确。

生成阶段只给模型原查询和固定指令。划分文件只用于选出查询 ID，不把目标文献、相关文献 ID 或相关性分值放入提示。所有方法复用同一条缓存伪文档，避免比较时混入不同采样内容。生成结果不会按检索表现修改、筛除或重生成；达到长度上限的输出也保留。

输出保存为 `artifacts/expansions.test.jsonl` 与 `.meta.json`，记录原查询、完整生成文本、token 数、是否达到上限、配置和会话耗时。支持在相同配置下续跑；不同配置、重复 ID、查询文本不匹配或缺失伪文档都会报错，防止悄悄只评测成功子集。

## 运行

以下命令均在 `project/` 下执行。Python 3.12 已验证。优先通过本项目虚拟环境运行，不修改系统 Python。

### 用已保存的伪文档复现全部检索

这一方式不需要模型、PyTorch、GPU 或生成 API。

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -m qe_ir download
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m qe_ir.experiment \
  --expansions artifacts/expansions.test.jsonl --output results/reproduced
.venv/bin/python -m qe_ir.analyze --results results/reproduced
.venv/bin/python -m qe_ir.verify --results results/reproduced
```

若不用 uv，可用 `python3 -m venv .venv` 后通过该环境的 pip 安装同一 requirements。

### 重新生成伪文档

安装基础依赖后，安装生成依赖。本次 CUDA 环境使用如下命令；CPU 环境可把 PyTorch 索引替换为 `https://download.pytorch.org/whl/cpu`。

```bash
uv pip install --python .venv/bin/python torch==2.8.0 \
  --index-url https://download.pytorch.org/whl/cu128
uv pip install --python .venv/bin/python transformers==4.51.3 huggingface-hub==0.30.2
.venv/bin/python -m qe_ir.generate --download-only
.venv/bin/python -m qe_ir.generate --output artifacts/expansions.regenerated.jsonl
.venv/bin/python -m qe_ir.experiment \
  --expansions artifacts/expansions.regenerated.jsonl --output results/regenerated
.venv/bin/python -m qe_ir.analyze \
  --results results/regenerated --expansions artifacts/expansions.regenerated.jsonl
```

可先用单独路径做 8 条查询的 smoke test，不覆盖正式缓存：

```bash
.venv/bin/python -m qe_ir.generate --limit 8 --output artifacts/smoke.jsonl
.venv/bin/python -m qe_ir.experiment --limit 8 \
  --expansions artifacts/smoke.jsonl --output results/smoke
```

greedy 固定配置能减少采样差异，但不同硬件、精度或软件版本仍可能生成不同文本。准确复核已交付指标应使用随项目保存的伪文档。`environment.freeze.txt` 记录实际运行环境，包括本机 CUDA 依赖；它用于审计，跨平台安装请用上面的依赖说明。

准备好依赖后，也可执行 `bash run_experiment.sh`。脚本运行测试、在数据不存在时下载数据、在缓存不存在时生成伪文档，然后完成正式评测和分析。若已有缓存不完整，评测会显式拒绝；先用 `python -m qe_ir.generate` 续跑。

### 单独运行基线和查看检索结果

```bash
.venv/bin/python -m qe_ir.experiment --output results/baselines
.venv/bin/python -m qe_ir.search --query "Vitamin D deficiency and immune response" --top-k 3
.venv/bin/python -m qe_ir.search --qid 1 --method q2doc --top-k 3
```

自定义新查询的扩展可通过 `--query "..." --method q2doc --pseudo "..."` 传入；不使用测试标签。工具打印实际文献 ID、标题、摘要，方便核查。

## 结果与文件

正式运行结果位于 [results/full/experiment_notes.md](results/full/experiment_notes.md)，逐查询案例位于 [results/full/cases.md](results/full/cases.md)。该记录由代码直接从实际运行文件生成，包括指标表、配对区间、退化比例和生成统计。

```text
project/
├── README.md                     任务选择、方法、评测与运行说明
├── protocol.json                 固定的实验设置和主比较
├── qe_ir/
│   ├── data.py                   下载、校验、加载数据
│   ├── retrieval.py              BM25 倒排索引与 TF-IDF PRF
│   ├── generate.py               固定版本的本地模型及生成缓存
│   ├── metrics.py                检索指标和配对 bootstrap
│   ├── experiment.py             六种方法、完整测试集评测
│   ├── analyze.py                导出图、案例、实验记录
│   ├── verify.py                 校验输入哈希、完整排名和指标一致性
│   └── search.py                 查看真实文献的命令行工具
├── tests/test_core.py            数学、指标和数据契约测试
├── data/                         官方压缩包、数据和校验清单
├── models/                       本地生成模型与校验凭据
├── artifacts/                    300 条真实生成文本及元数据
├── results/full/                 CSV、TREC 排名、图和实验记录
└── run_experiment.sh             测试、评测、分析入口
```

每组实验保存 `summary.csv`、`per_query.csv`、各方法的 `.trec` 排名（每条查询前 100 篇）、`comparisons.json` 和 `manifest.json`。manifest 包含输入数据、生成缓存和代码的 SHA-256。分析输出 `metrics.png`、`metrics.pdf`、`cases.md` 与 `experiment_notes.md`，适合后续制作课程报告。

单元测试验证 BM25 手算值、重复查询的线性影响、PRF 权重质量、否定词保留、多相关文献的 nDCG/Recall、MRR 截断、重复排序拒绝、bootstrap 配对和缺失/过期缓存拒绝。

独立指标核对可选安装 `requirements-validation.txt`，运行 `.venv/bin/python -m qe_ir.verify_reference`。它通过 pytrec-eval-terrier 的 trec_eval 实现核对全部逐查询指标，保存 `reference_evaluation.json`。为保持本项目确定的同分排序，核对时把已保存的名次转为严格递减分数；MRR@10 在前十篇截断后核对。

## 解释结果时的限制

生成式扩展有可能降低均值，或提高召回却损害前排排序；负结果同样回答本项目问题。逐查询排序退化是操作性观察，不能自动证明模型产生了事实幻觉。案例按极端差值选取，不能用来估计某类科学错误的发生率。

本实验不能排除公开基准进入生成模型预训练数据的可能性；不能从英文科学摘要推断中文课程资料或私有文档的效果；不能由小模型的结果推断所有大模型。正反证据都可能与论断相关，未标注文献也不等于已经人工确认不相关。

检索耗时只作本实现的运行记录，不含建索引、模型下载、加载和生成。共享机器负载、分词缓存与 Python 实现都影响耗时，不应拿来与论文的检索引擎延迟直接比较。生成会话记录为批量生成的摊销用时，不是在线单请求延迟。

与本项目直接对应的核心阅读：[Query2doc, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.585/)。HyDE 的背景和方法区别见 [HyDE, ACL 2023](https://aclanthology.org/2023.acl-long.99/)；本地课程工作区的 `../reading/` 保留了阅读分析，本 Git 仓库只包含本次实验项目及报告。
