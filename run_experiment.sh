#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
QE_PYTHON="${QE_PYTHON:-.venv/bin/python}"
"$QE_PYTHON" -m unittest discover -s tests -v
if [ ! -f data/scifact/corpus.jsonl ]; then
    "$QE_PYTHON" -m qe_ir download
fi
if [ ! -s artifacts/expansions.test.jsonl ]; then
    "$QE_PYTHON" -m qe_ir.generate
fi
"$QE_PYTHON" -m qe_ir.experiment --expansions artifacts/expansions.test.jsonl --output results/full
"$QE_PYTHON" -m qe_ir.analyze
"$QE_PYTHON" -m qe_ir.verify
