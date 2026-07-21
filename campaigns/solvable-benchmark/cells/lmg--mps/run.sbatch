#!/bin/bash
#SBATCH -J lmg-mps
#SBATCH -o run-%j.out
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--mps
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-4}
export JULIA_NUM_THREADS=1
: "${RUN_N:?need RUN_N}"; : "${RUN_D:?need RUN_D}"; : "${RUN_OUT:?need RUN_OUT}"
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} N=$RUN_N D=$RUN_D mpo=${RUN_MPO:-fsm} start=$(date -Is)"
julia --project=. lmg_mps.jl --N "$RUN_N" --D "$RUN_D" --h "${RUN_H:-0.5}" --J 1.0 \
      --mpo "${RUN_MPO:-fsm}" --maxiter "${RUN_MAXITER:-200}" --tol "${RUN_TOL:-1e-11}" --out "$RUN_OUT"
echo "exit=$? end=$(date -Is)"
