#!/bin/bash
#SBATCH -J lmg-mps-ladder
#SBATCH -o ladder-%j.out
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--mps
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
export JULIA_NUM_THREADS=1
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} start=$(date -Is)"
# validate (gen vs fsm vs oracle) then D-series @ N=256 and N-ladder @ D=16
julia --project=. lmg_mps.jl --mpo fsm --maxiter 100 --tol 1e-11 \
  --sweep "256:4 256:8 256:16 256:32 256:64 64:16 1024:16 4096:16 16384:16 65536:16"
echo "exit=$? end=$(date -Is)"
