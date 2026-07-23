#!/bin/bash
# Production run for cell ising-2d-onsager--mcrg: Swendsen MCRG at exact Kc,
# L = 6561 = 3^8, 32 walker processes, deadline-driven sample count.
set -uo pipefail

REPO=/hpc2hdd/home/hzhou361/quantum.harness
CELL=/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--mcrg
PY=$CELL/.venv/bin/python
SCRIPT=$REPO/scripts/ising-2d-onsager--mcrg_swendsen.py
OUT=$REPO/results/prod-L6561
mkdir -p "$OUT"
export PYTHONUNBUFFERED=1

"$PY" "$SCRIPT" --size 6561 --walkers 32 --therm-cycles 150 --meas-cycles 0 \
    --wolff-per-cycle 3 --start cold --max-wall-s 10500 --seed 20260722 \
    --u-exact -1.4143084277 \
    --output "$OUT/manifest.json" --run-dir "$CELL/prod-L6561"
echo "PROD-DONE"
