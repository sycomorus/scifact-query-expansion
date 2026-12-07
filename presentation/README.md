# 约 10 分钟的课程展示

中文 Beamer 展示，16:9，12 页主讲 + 2 页备份。页面保持简洁，未嵌入长篇讲者注释或逐条动画。Beamer 的成品为 PDF，编辑源为 LaTeX。

- 成品：`output/query_expansion_presentation.pdf`
- 可编辑源：`output/presentation_sources.zip`
- 总览：`output/presentation_overview.png`
- 检查记录：`output/presentation_verification.json`

## 建议节奏

| 页 | 内容 | 用时 |
|---|---|---:|
| 1 | 标题与研究问题 | 20 秒 |
| 2 | 为什么需要扩展 | 45 秒 |
| 3 | 任务与数据 | 55 秒 |
| 4 | 生成、加权、检索 | 65 秒 |
| 5 | 六组实验与指标 | 50 秒 |
| 6 | 完整测试集的主结果 | 60 秒 |
| 7 | 权重差异与召回权衡 | 50 秒 |
| 8 | 逐查询收益与退化 | 50 秒 |
| 9 | 成功与失败案例 | 65 秒 |
| 10 | 更强锚定的代价 | 55 秒 |
| 11 | 成本、复现与局限 | 45 秒 |
| 12 | 结论与公开仓库 | 40 秒 |
| 合计 | 主讲 12 页 | 600 秒 |

第 13–14 页用于答疑，不计入 10 分钟主讲。建议先说明任务，再讲固定变量；第 7 页明确区分“n=5 对 BM25 的主比较”和“n=5 对 n=1 的探索性比较”。案例只展示真实排序变化，不证明某个词的因果影响。

## 编译与修改

在仓库根目录或源码包解压后的根目录运行：

```bash
bash build_presentation.sh
```

依赖：TeX Live 的 Beamer、ctex、TikZ、qrcode，XeLaTeX、latexmk、Python 3 和 Poppler（pdfinfo、pdffonts、pdftotext）。字体：TeX Gyre Heros、TeX Gyre Cursor、Noto Sans CJK SC、Noto Sans Mono CJK SC。

`slides.tex` 编辑内容，`theme.tex` 编辑样式。已包含矢量图和数据宏，正常编译不需要模型、数据集或 Python 科学计算环境。上传 `presentation/` 内容到 Overleaf 后，选择 XeLaTeX 和 `slides.tex`。

在完整项目中更新图表和数值：

```bash
.venv/bin/python presentation/build_assets.py
bash build_presentation.sh
.venv/bin/python presentation/render_preview.py
```

图表和数值取自保存的实验结果，来源哈希见 `generated/presentation_data.json`。最后一条命令用于生成页面总览，需要 Pillow 和 pdftoppm，不影响 PDF 编译。冻结的检索程序和原始实验结果不因制作幻灯片而修改。
