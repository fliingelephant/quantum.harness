#!/bin/bash
#SBATCH -J tc-mps-front
#SBATCH -p i64m512u
#SBATCH -c 64
#SBATCH -t 00:30:00
#SBATCH -o results/frontier/slurm-%j.out
# Toric-code x MPS ladder at exact bond dim D=2^(W-1), on one 64-core node.
# 30 min wall x 64 cores = 32 core-h (<= 100 cap AND <= 3 h).  Spec picks the W
# rungs (spec_frontier.json).  Early-stop observer + incremental manifest: a
# timeout loses at most the running cell, and each completed W is a frontier point.
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
mkdir -p results/frontier
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-64}
export JULIA_NUM_THREADS=1
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} start=$(date -Is)"
stdbuf -oL -eL julia --project=. -t 1 --startup-file=no toric_dmrg.jl \
    --spec spec_frontier.json --out results/frontier --threads "${SLURM_CPUS_PER_TASK:-64}"
echo "end=$(date -Is)"
