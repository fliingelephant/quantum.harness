#!/bin/bash
# Validation / bug-gate: flux-free vs full-space cross-check (L=2,3) + flux-free L=4.
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--ed
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export PYTHONUNBUFFERED=1
echo "PROGRESS validate start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-1}"
.venv/bin/python run_cell.py validate
echo "PROGRESS validate done $(date -u +%FT%TZ)"
