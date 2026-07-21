#!/bin/bash
# AKLT VMC calibration: lock the fastest STABLE recipe + measure onthefly-QGT rate
# scaling to size the frontier. Holomorphic SR is stabilized on cluster JAX 0.10.2
# by diag_scale (flat diag_shift alone NaN-s); non-holo lr=0.01 is the fallback.
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-16}" PYTHONUNBUFFERED=1
PY=.venv/bin/python
echo "PROGRESS cal start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?}"

# fastest-stable-lr search at L=8 (converged): higher lr = fewer iters = less core-h
for LR in 0.02 0.03; do
  echo "PROGRESS conv L=8 lr=$LR start $(date -u +%FT%TZ)"
  $PY aklt_vmc.py --L 8 --mode vmc --ansatz rbmmultival --dtype complex --alpha 2 \
    --sampler exchange --sector sz0 --optimizer sr --diag-scale 0.15 \
    --lr $LR --lr-final 0.003 --warmup-steps 40 --diag-shift 0.12 --diag-shift-final 0.02 \
    --n-samples 3072 --n-samples-final 32768 --n-iter 1000 --n-seeds 2 --progress-every 200 \
    --measure-szsz --out cal_L8_lr${LR}.json \
    && echo "PROGRESS conv L=8 lr=$LR done $(date -u +%FT%TZ)" || echo "PROGRESS conv L=8 lr=$LR nonzero"
done

# onthefly-QGT rate scaling (compile + steady s/it) for frontier sizing
for L in 16 24 32; do
  echo "PROGRESS rate L=$L start $(date -u +%FT%TZ)"
  $PY aklt_vmc.py --L $L --mode vmc --ansatz rbmmultival --dtype complex --alpha 2 \
    --sampler exchange --sector sz0 --optimizer sr --qgt onthefly --diag-scale 0.15 \
    --lr 0.02 --lr-final 0.01 --warmup-steps 20 --diag-shift 0.15 --diag-shift-final 0.05 \
    --n-samples 2048 --n-iter 70 --progress-every 20 --out rate_L${L}.json \
    && echo "PROGRESS rate L=$L done $(date -u +%FT%TZ)" || echo "PROGRESS rate L=$L nonzero"
done
echo "PROGRESS cal done $(date -u +%FT%TZ)"
