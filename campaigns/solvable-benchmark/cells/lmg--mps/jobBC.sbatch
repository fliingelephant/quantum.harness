#!/bin/bash
#SBATCH -J lmg-mps-BC
#SBATCH -o jobBC-%j.out
set -euo pipefail
BASE=/hpc2hdd/home/hzhou361/harness-runs/lmg--mps
mkdir -p "$BASE/out-$SLURM_JOB_ID" && cd "$BASE/out-$SLURM_JOB_ID"
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
export JULIA_NUM_THREADS=1
: "${SWEEP:?need SWEEP like '131072:4'}"
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} outdir=out-$SLURM_JOB_ID sweep=$SWEEP start=$(date -Is)"
julia --project="$BASE" "$BASE/lmg_mps.jl" --mpo fsm --init polarized --maxiter 8 --tol 1e-11 \
  --sweep "$SWEEP"
echo "exit=$? end=$(date -Is)"
