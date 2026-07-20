#!/bin/bash
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/toric-code--mf/slurm-frontier-%j.out
# toric-code x mf FRONTIER (debug partition): largest explicit lattice on an idle
# 512 GB debug node.  L=88000 -> n=2L^2=1.55e10 qubits, peak ~434 GB (56 B/L^2),
# ~2 SCF iters at ~4 min/iter => ~10 min, well under the 30-min debug cap.
# Memory-bound single-threaded numpy: 2 cores, pin BLAS/OpenMP to 1 thread.
set -euo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONUNBUFFERED=1
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--mf
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} mem=${SLURM_MEM_PER_NODE:-?}MB start=$(date +%T)"
.venv/bin/python cluster_run.py \
    --sizes 88000 --dtype float32 --init stripe \
    --progress-every 1 --iters 60 --tol 1e-6 \
    --out results/frontier.json
echo "exit=$? end=$(date +%T)"
