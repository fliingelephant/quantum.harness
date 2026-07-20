#!/bin/bash
# Frontier: flux-free ED at L=5 (n=50, D=2^26) then L=6 memory-wall attempt.
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--ed
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export PYTHONUNBUFFERED=1
echo "PROGRESS frontier start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-1} mem=$(free -g | awk '/Mem/{print $2}')G"
.venv/bin/python run_cell.py frontier5
echo "PROGRESS L5 done $(date -u +%FT%TZ); attempting L6 (expected memory wall)"
.venv/bin/python run_cell.py frontier6 || echo "PROGRESS L6 subprocess non-zero exit (expected wall)"
echo "PROGRESS frontier done $(date -u +%FT%TZ)"
