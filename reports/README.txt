Project reports: Anchoring Pseudo-Document Query Expansion for Scientific Evidence Retrieval
Author: 周泽同 / Zetong Zhou, Student ID: BY2606612

DELIVERABLES
  output/project_report_zh.pdf       Chinese course project report
  output/project_report_en.pdf       English course project report
  output/report_sources.zip          Standalone editable LaTeX sources and assets
  output/report_verification.json    Page counts, hashes, and typesetting checks

BUILD
From the repository or unpacked source archive root:
  bash build_reports.sh

Requirements: TeX Live with acmart, ctex, fontspec, TikZ, flushend,
XeLaTeX, BibTeX, latexmk, Python 3, and Poppler (pdfinfo/pdftotext).
Chinese fonts: Noto Serif CJK SC, Noto Sans CJK SC, Noto Sans Mono CJK SC,
and AR PL KaitiM GB. Font selection is explicit in report_zh.tex.
Optional figure regeneration also uses Droid Sans Fallback for Chinese
TrueType glyphs, with DejaVu Sans for Latin text and mathematical symbols.
Generated figures and tables are included, so ordinary compilation does
not need the dataset, a GPU, or Python plotting dependencies.

Overleaf: upload the contents of reports/, use XeLaTeX, and select
report_zh.tex or report_en.tex as the main file. Adapt only font names
if the installed Chinese font set differs.

LAYOUT
Official ACM acmart class, sigconf two-column layout, nonacm option.
The course report is not represented as an accepted ACM publication.
Body size, column width, and page margins are not enlarged to meet length.
Template source: https://www.acm.org/publications/proceedings-template
Reference template: https://www.overleaf.com/latex/templates/acm-conference-proceedings-new-master-template/pnrfvrrdbfwt
Local class: acmart 2024/02/04 v2.03, as installed with this TeX Live.

EVIDENCE
Tables and figures are generated from results/full/ and the saved
300-query expansion cache. reports/build_assets.py refreshes them when
run from the complete repository environment with the dataset available.
Its post-hoc baseline-score strata are descriptive and are not training
or test-parameter selection. generated/report_statistics.json records
the derived values and input hashes. The frozen retrieval implementation
is commit 32e9037; reporting scripts do not modify its source or results.

Both reports have the same methods, numbers, claims and limitations.
English is edited for readable exposition, not a word-for-word translation.
The main n=5 vs BM25 interval excludes zero, whereas the n=5 vs n=1
interval includes zero. Neither report claims strict Query2doc replication,
HyDE evaluation, an optimal repetition count, or population-wide error rates.

REPOSITORY
https://github.com/sycomorus/scifact-query-expansion
The repository is public and can be accessed without signing in.
