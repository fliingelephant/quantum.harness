#!/bin/bash
# lmg--polyopt VALIDATION job: bug gate (N=8, order 2&3 convergence) + 1/N ladder.
# Certified LMG e0_per_spin lower bounds via collective su(2) moment-SOHS (NCTSSoS).
#SBATCH -J lmg-polyopt-val
#SBATCH -c 1
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/lmg--polyopt/out/%x-%j.out
set -euo pipefail
export PYTHONUNBUFFERED=1
WD=/hpc2hdd/home/hzhou361/harness-runs/lmg--polyopt
export JULIA_DEPOT_PATH="$WD/depot"   # cell-private depot (shared juliaup lock-contended by siblings)
cd "$WD"
mkdir -p out
echo "[val] host=$(hostname) start=$(date -Is)"
"$WD/julia-1.12.6/bin/julia" --project="$WD/env" "$WD/lmg_polyopt.jl" "$WD/out/val.jsonl" \
    8:2 8:3 100:2 10000:2:1e-12 1000000:2:1e-12 100000000:2:1e-12
echo "[val] done=$(date -Is)"
cat "$WD/out/val.jsonl"
