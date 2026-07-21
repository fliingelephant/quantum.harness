#!/bin/bash
# L=6 dice machine: roll seeds 9..16 with early aborts (exact-trap ~30s, no-
# escape-by-100 ~5min), stop rolling on first escape and refine it (350 it),
# deep-re-equilibrated final measurement. Pinned to an idle 128c AMD debug node.
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-16}"
export PYTHONUNBUFFERED=1
echo "PROGRESS dbg6d start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?}"
.venv/bin/python toric_vmc.py --L 6 --mode vmc --ansatz rbmsymm --dtype complex --sampler local \
    --alpha 2 --n-iter 350 --lr 0.06 --lr-final 0.006 --n-samples 4096 \
    --n-samples-final 16384 --warmup 50 --n-seeds 8 --seed 9 --var-cap 1e-4 \
    --escape-by 100 --escape-thresh -0.8 --progress-every 25 --out dbgd_L6.json \
  && echo "PROGRESS dbg6d done $(date -u +%FT%TZ)" || echo "PROGRESS dbg6d exited nonzero $(date -u +%FT%TZ)"
