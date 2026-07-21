#!/bin/bash
# lmg--polyopt FRONTIER job: largest size. Collective su(2) SDP is N-independent,
# so N=1e9 (matches lmg--ed) and N=1e12 (one trillion spins) cost the same <1s solve.
#SBATCH -J lmg-polyopt-frontier
#SBATCH -c 1
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/lmg--polyopt/out/%x-%j.out
set -euo pipefail
export PYTHONUNBUFFERED=1
WD=/hpc2hdd/home/hzhou361/harness-runs/lmg--polyopt
export JULIA_DEPOT_PATH="$WD/depot"   # cell-private depot (shared juliaup lock-contended by siblings)
cd "$WD"
mkdir -p out
echo "[frontier] host=$(hostname) start=$(date -Is)"
"$WD/julia-1.12.6/bin/julia" --project="$WD/env" "$WD/lmg_polyopt.jl" "$WD/out/frontier.jsonl" \
    1000000000:2:1e-12 1000000000000:2:1e-12
echo "[frontier] done=$(date -Is)"
cat "$WD/out/frontier.jsonl"
