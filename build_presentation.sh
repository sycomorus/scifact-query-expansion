#!/usr/bin/env bash
set -euo pipefail
presentation_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$presentation_root/presentation_build" "$presentation_root/output"
cd "$presentation_root/presentation"
latexmk -xelatex -interaction=nonstopmode -halt-on-error \
  -outdir=../presentation_build slides.tex > ../presentation_build/compile.log 2>&1
cp ../presentation_build/slides.pdf ../output/query_expansion_presentation.pdf
cd "$presentation_root"
python3 presentation/verify_presentation.py
