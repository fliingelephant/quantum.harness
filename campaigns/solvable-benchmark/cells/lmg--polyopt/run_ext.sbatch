#!/bin/bash
# lmg--polyopt EXTENSION job: margin-safe frontier bracketing between 1e9 and 1e12.
# N=1e10, 1e11 (rigorous-margin candidates) + N=1e12 repeat (documents residual straddle).
#SBATCH -J lmg-polyopt-ext
#SBATCH -c 1
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/lmg--polyopt/out/%x-%j.out
set -euo pipefail
export PYTHONUNBUFFERED=1
WD=/hpc2hdd/home/hzhou361/harness-runs/lmg--polyopt
export JULIA_DEPOT_PATH="$WD/depot"   # cell-private depot (shared juliaup lock-contended by siblings)
cd "$WD"
mkdir -p out
echo "[ext] host=$(hostname) start=$(date -Is)"
"$WD/julia-1.12.6/bin/julia" --project="$WD/env" "$WD/lmg_polyopt.jl" "$WD/out/ext.jsonl" \
    10000000000:2:1e-12 100000000000:2:1e-12 1000000000000:2:1e-12
echo "[ext] done=$(date -Is)"
cat "$WD/out/ext.jsonl"
