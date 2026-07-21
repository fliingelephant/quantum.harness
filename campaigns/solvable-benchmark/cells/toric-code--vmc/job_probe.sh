#!/bin/bash
# Debug hedge (instant, free, 30-min cap): bank L=4 reliably with 3 seeds, then
# a best-effort L=5 (2 seeds) if walltime allows. Multi-seed dodges the exact-
# eigenstate traps; incremental partial dumps survive a walltime cut.
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-16}"
export PYTHONUNBUFFERED=1
PY=.venv/bin/python

echo "PROGRESS probe start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?}"
echo "PROGRESS probe L=4 (2 seeds) $(date -u +%FT%TZ)"
$PY toric_vmc.py --L 4 --mode vmc --ansatz rbmsymm --dtype complex --sampler local \
    --alpha 2 --n-iter 300 --lr 0.06 --lr-final 0.006 --n-samples 3072 \
    --n-samples-final 8192 --warmup 50 --n-seeds 2 --progress-every 25 \
    --out probe_L4.json && echo "PROGRESS probe L=4 done $(date -u +%FT%TZ)"
echo "PROGRESS probe L=5 (2 seeds, best-effort) $(date -u +%FT%TZ)"
$PY toric_vmc.py --L 5 --mode vmc --ansatz rbmsymm --dtype complex --sampler local \
    --alpha 2 --n-iter 400 --lr 0.06 --lr-final 0.008 --n-samples 2048 \
    --n-samples-final 8192 --warmup 50 --n-seeds 2 --progress-every 25 \
    --out probe_L5.json && echo "PROGRESS probe L=5 done $(date -u +%FT%TZ)"
echo "PROGRESS probe done $(date -u +%FT%TZ)"
