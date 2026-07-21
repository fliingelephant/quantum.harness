#!/bin/bash
#SBATCH -J lmg-mps-selftest
#SBATCH -o selftest-%j.out
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--mps
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-4}
export JULIA_NUM_THREADS=1
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} start=$(date -Is)"
julia --project=. lmg_mps.jl --selftest
echo "exit=$? end=$(date -Is)"
