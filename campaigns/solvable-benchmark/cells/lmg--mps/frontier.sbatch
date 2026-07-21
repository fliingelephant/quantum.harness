#!/bin/bash
#SBATCH -J lmg-mps-frontier
#SBATCH -o frontier-%j.out
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--mps
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
export JULIA_NUM_THREADS=1
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} start=$(date -Is)"
# polarized (symmetry-broken mean-field) init, D=8; ascending N so the largest
# completed point survives a walltime kill. Each point self-validates vs oracle.
julia --project=. lmg_mps.jl --mpo fsm --init polarized --D 8 --maxiter 60 --tol 1e-11 \
  --sweep "4096:8 16384:8 65536:8 131072:8 262144:8 524288:8 1048576:8"
echo "exit=$? end=$(date -Is)"
