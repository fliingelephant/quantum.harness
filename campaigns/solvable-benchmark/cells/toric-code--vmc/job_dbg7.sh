#!/bin/bash
# Debug chunk: L=7 only (seeds 1-2, 200 it). Self-contained 29-min unit;
# slurm's 16-core/user debug cap serializes my chunks. Partial dumps survive cuts.
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-16}"
export PYTHONUNBUFFERED=1
echo "PROGRESS dbg7 start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?}"
.venv/bin/python toric_vmc.py --L 7 --mode vmc --ansatz rbmsymm --dtype complex --sampler local \
    --alpha 2 --n-iter 200 --lr 0.06 --lr-final 0.006 --n-samples 4096 \
    --n-samples-final 16384 --warmup 50 --n-seeds 2 --seed 1 --var-cap 1e-4 \
    --progress-every 25 --out dbg_L7.json \
  && echo "PROGRESS dbg7 done $(date -u +%FT%TZ)" || echo "PROGRESS dbg7 exited nonzero $(date -u +%FT%TZ)"
