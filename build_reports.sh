#!/usr/bin/env bash
set -euo pipefail
report_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$report_root/report_build" "$report_root/output"
cd "$report_root/reports"
for report_language in zh en; do
    printf 'Compiling %s report with ACM sigconf layout...\n' "$report_language"
    latexmk -xelatex -interaction=nonstopmode -halt-on-error \
      -outdir=../report_build "report_${report_language}.tex" \
      > "../report_build/compile_${report_language}.log" 2>&1
    cp "../report_build/report_${report_language}.pdf" "../output/project_report_${report_language}.pdf"
done
cd "$report_root"
python3 reports/verify_reports.py
