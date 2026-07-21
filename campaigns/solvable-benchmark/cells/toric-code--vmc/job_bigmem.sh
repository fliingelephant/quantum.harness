#!/bin/bash
# CPU frontier ladder on i96m3tu (bigmem) — justification for the unusual
# partition: i64m512u is saturated (58-deep Priority queue, no backfill in
# ~1.5 h even for 30-min jobs), a128m512u near-full, debug capped at 30 min /
# 16 shared cores, and GPU (A40) is unusable for complex128 VMC (FP64 ~1/64
# FP32; two failed attempts). A 24-core slice of one 96-core bigmem node at Low
# price tier for <=3 h matches the harness doctrine: an idle partition that
# matches needs beats a contested default. Sibling job 10018837 proved short
# small jobs start here quickly.
#
# Ladder L=5,6,7 smallest-first (L=4 already banked): 3 seeds x 450 it each,
# alpha=2 RBMSymm, --var-cap 1e-4 (near-eigenstate restore only), incremental
# partial dumps survive the 3-h cap. TAG=bigmem avoids file collision with the
# still-queued i64m512u job's frontresult_* outputs.
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-24}"
export PYTHONUNBUFFERED=1
PY=.venv/bin/python

echo "PROGRESS bigmem start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?}"
for L in 5 6 7; do
  echo "PROGRESS bigmem L=$L start $(date -u +%FT%TZ)"
  $PY toric_vmc.py --L $L --mode vmc --ansatz rbmsymm --dtype complex --sampler local \
      --alpha 2 --n-iter 450 --lr 0.06 --lr-final 0.006 --n-samples 4096 \
      --n-samples-final 16384 --warmup 50 --n-seeds 3 --var-cap 1e-4 \
      --progress-every 25 --out bigmem_L${L}.json \
    && echo "PROGRESS bigmem L=$L done $(date -u +%FT%TZ)" \
    || echo "PROGRESS bigmem L=$L exited nonzero $(date -u +%FT%TZ)"
done
echo "PROGRESS bigmem done $(date -u +%FT%TZ)"
