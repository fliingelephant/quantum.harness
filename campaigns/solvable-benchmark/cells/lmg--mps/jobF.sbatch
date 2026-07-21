#!/bin/bash
#SBATCH -J lmg-mps-F
#SBATCH -o jobF-%j.out
set -euo pipefail
BASE=/hpc2hdd/home/hzhou361/harness-runs/lmg--mps
mkdir -p "$BASE/out-$SLURM_JOB_ID" && cd "$BASE/out-$SLURM_JOB_ID"
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
export JULIA_NUM_THREADS=1
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} outdir=out-$SLURM_JOB_ID start=$(date -Is)"
# 65536:4 first: validates D=4-polarized accuracy at scale and measures its rate
# before committing the 3 h budget to the 2^21 rung (ascending, partial-insured).
julia --project="$BASE" "$BASE/lmg_mps.jl" --mpo fsm --init polarized --maxiter 8 --tol 1e-11 \
  --sweep "65536:4 2097152:4"
echo "exit=$? end=$(date -Is)"
