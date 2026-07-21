#!/bin/bash
# AKLT VMC validation / bug-gate + rate measurement (debug partition, robust recipe).
#  (1) check gate at L=8 : NetKet H == oracle (E0=-16/3, gap=0.6997).
#  (2) CONVERGED RBMMultiVal at L=8 and L=10 (oracle scale): establish the honest
#      converged variational rel_err. CONSERVATIVE recipe (lr=0.01, high diag_shift
#      floor, multi-seed + NaN-abort) because the cluster JAX 0.10.2 is more
#      NaN-prone than the dev laptop.
#  (3) rate probes L=16/24/32 (60 iters, post-compile s/it + XLA compile time) to
#      size the frontier run.
# Each run writes JSON immediately (walltime-safe). RBMMultiVal is the ansatz:
# stable for spin-1 (one-hot d=3); RBMSymm's SR is singular (gauge redundancy) and
# NaN-s regardless of recipe.
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-16}"
export PYTHONUNBUFFERED=1
PY=.venv/bin/python

echo "PROGRESS validate start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?}"
echo "PROGRESS check L=8"; $PY aklt_vmc.py --L 8 --mode check 2>&1 | grep -oE '"e0_rel_err": [^,]*|"gap": [^,]*'

# robust converged recipe
CONV="--mode vmc --ansatz rbmmultival --dtype complex --alpha 2 --sampler exchange --sector sz0 \
  --optimizer sr --lr 0.01 --lr-final 0.002 --warmup-steps 40 --diag-shift 0.12 --diag-shift-final 0.02 \
  --n-samples 3072 --n-samples-final 32768 --n-seeds 2 --progress-every 150 --measure-szsz"

for L in 8 10; do
  echo "PROGRESS converged L=$L start $(date -u +%FT%TZ)"
  $PY aklt_vmc.py --L $L $CONV --n-iter 900 --out conv_L${L}.json \
    && echo "PROGRESS converged L=$L done $(date -u +%FT%TZ)" \
    || echo "PROGRESS converged L=$L nonzero $(date -u +%FT%TZ)"
done

# rate probes: compile time + steady-state s/it vs L (single seed, few iters)
for L in 16 24 32; do
  echo "PROGRESS rate-probe L=$L start $(date -u +%FT%TZ)"
  $PY aklt_vmc.py --L $L --mode vmc --ansatz rbmmultival --dtype complex --alpha 2 \
    --sampler exchange --sector sz0 --optimizer sr --lr 0.01 --lr-final 0.008 --warmup-steps 20 \
    --diag-shift 0.15 --diag-shift-final 0.05 --n-samples 2048 --n-iter 60 --progress-every 20 \
    --out rate_L${L}.json \
    && echo "PROGRESS rate-probe L=$L done $(date -u +%FT%TZ)" \
    || echo "PROGRESS rate-probe L=$L nonzero $(date -u +%FT%TZ)"
done
echo "PROGRESS validate done $(date -u +%FT%TZ)"
