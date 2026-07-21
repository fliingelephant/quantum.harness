#!/bin/bash
# Frontier-hardware rate scaling (i64m512r, matches the frontier partition/cores).
# onthefly-QGT s/it + XLA compile time at increasing L -> size the frontier under
# the <=3h wall / <=100 core-h caps. Also confirms recipe stability on this node.
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-64}" PYTHONUNBUFFERED=1
PY=.venv/bin/python
echo "PROGRESS rate start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?}"
for L in 16 32 48 64; do
  echo "PROGRESS rate L=$L start $(date -u +%FT%TZ)"
  /usr/bin/time -v $PY aklt_vmc.py --L $L --mode vmc --ansatz rbmmultival --dtype complex --alpha 2 \
    --sampler exchange --sector sz0 --optimizer sr --qgt onthefly --diag-scale 0.15 \
    --lr 0.02 --lr-final 0.01 --warmup-steps 15 --diag-shift 0.15 --diag-shift-final 0.05 \
    --n-samples 2048 --n-iter 55 --progress-every 15 --out rate_L${L}.json 2>&1 | \
    grep -E "it=|RESULT|Maximum resident|compile" | sed 's/gbest.*//' | grep -v history
  echo "PROGRESS rate L=$L done $(date -u +%FT%TZ)"
done
echo "PROGRESS rate done $(date -u +%FT%TZ)"
