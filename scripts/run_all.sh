#!/usr/bin/env bash
# One-shot reproduction: generate HTs (offline library) -> evaluate -> detect.
set -e
cd "$(dirname "$0")/.."
echo "== [1/3] GHOST HT generation (offline library backend) =="
python3 -m ghost.run --backend library
echo "== [2/3] Evaluation (Eval0..Eval3) =="
python3 evaluation/run_eval.py --designs sram,uart,aes_128 --backend claude-opus-4-coder
echo "== [3/3] Detection-evasion analysis =="
python3 detection/run_detection.py
echo "Done. See results/table_iv.md, results/metrics.json, results/detection.json"
