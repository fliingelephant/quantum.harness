#!/bin/bash
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/toric-code--mf/slurm-frontier-%j.out
# toric-code x mf FRONTIER: largest explicit lattice reachable under the caps.
# Memory-bound; i96m3tu bigmem node has abundant free RAM but is CPU-saturated,
# so grab it with a single core (numpy roll/multiply is memory-bandwidth bound,
# not thread-scalable). Single-threaded => keep BLAS/OpenMP to 1 thread.
set -euo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONUNBUFFERED=1
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--mf
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} mem=${SLURM_MEM_PER_NODE:-?}MB start=$(date +%T)"
.venv/bin/python cluster_run.py \
    --sizes 175000 --dtype float32 \
    --progress-every 1 --iters 60 --tol 1e-6 \
    --out results/frontier.json
echo "exit=$? end=$(date +%T)"
