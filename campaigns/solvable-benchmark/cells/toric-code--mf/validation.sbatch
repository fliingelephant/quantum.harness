#!/bin/bash
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/toric-code--mf/slurm-val-%j.out
# toric-code x mf : oracle-scale bug gate (L=3, n=18) + size-independence series.
# Confirms e0 -> -1/2 at every size (the intrinsic MF bias vs exact e0=-1).
# Also measures peak RSS + per-iteration wall at L=40000 to size the frontier.
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--mf
export PYTHONUNBUFFERED=1
echo "host=$(hostname) cpus=$SLURM_CPUS_PER_TASK mem=${SLURM_MEM_PER_NODE:-?} start=$(date +%T)"
.venv/bin/python cluster_run.py \
    --sizes 3,1000,10000,40000 --dtype float32 \
    --progress-every 1 --iters 200 --tol 1e-7 \
    --out results/validation.json
echo "exit=$? end=$(date +%T)"
