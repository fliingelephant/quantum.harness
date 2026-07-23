#!/bin/bash
# Validation + rate-smoke job for cell ising-2d-onsager--mcrg.
# Legs: throughput/RSS smokes at L=2187 and L=6561, then oracle-gated
# physics at L=81 (K = Kc exact and K = 0.5 i.e. T = 2.0).
set -uo pipefail

REPO=/hpc2hdd/home/hzhou361/quantum.harness
CELL=/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--mcrg
PY=$CELL/.venv/bin/python
SCRIPT=$REPO/scripts/ising-2d-onsager--mcrg_swendsen.py
OUT=$REPO/results/val-L81
mkdir -p "$OUT"
export PYTHONUNBUFFERED=1

run_leg () {
    name=$1; shift
    echo "=== LEG $name start $(date -u +%FT%TZ) ==="
    "$PY" "$SCRIPT" "$@" \
        --output "$OUT/$name.manifest.json" \
        --run-dir "$CELL/val-L81/$name" \
        || echo "LEG-FAILED $name"
    echo "=== LEG $name end $(date -u +%FT%TZ) ==="
}

run_leg smoke2187 --size 2187 --walkers 8 --therm-cycles 3 --meas-cycles 10 \
    --max-wall-s 540 --seed 101
run_leg smoke6561 --size 6561 --walkers 8 --therm-cycles 2 --meas-cycles 8 \
    --max-wall-s 900 --seed 102
run_leg L81-kc --size 81 --walkers 8 --therm-cycles 500 --meas-cycles 20000 \
    --max-wall-s 700 --seed 103 --u-exact -1.4218976109
run_leg L81-T2 --size 81 --walkers 8 --kappa 0.5 --therm-cycles 300 \
    --meas-cycles 10000 --max-wall-s 500 --seed 104 \
    --u-exact -1.7455645753488485
echo "ALL-LEGS-DONE"
