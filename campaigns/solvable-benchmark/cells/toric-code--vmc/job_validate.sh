#!/bin/bash
# Validation / bug-gate + rate measurement: RBMSymm VMC at L=2,3,4,5.
# L=2,3 have the oracle (gsd/gap); all L have the analytic ground-state energy
# E0/qubit = -1 (frustration-free). Each L writes its JSON immediately so a
# walltime cut keeps completed sizes. Measures per-iteration rate to size the
# frontier run.
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--vmc
export NETKET_ENABLE_X64=1
export JAX_ENABLE_X64=1
export JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-16}"
export PYTHONUNBUFFERED=1
PY=.venv/bin/python

echo "PROGRESS validate start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?}"
# check gate first (fast exact-diagonalization confirmation at L=2,3)
for L in 2 3; do
  echo "PROGRESS check L=$L"; $PY toric_vmc.py --L $L --mode check
done
# VMC validation runs
for L in 2 3 4 5; do
  echo "PROGRESS vmc L=$L start $(date -u +%FT%TZ)"
  $PY toric_vmc.py --L $L --mode vmc --ansatz rbmsymm --dtype complex --sampler local \
      --alpha 4 --n-iter 400 --lr 0.05 --lr-final 0.005 --n-samples 4096 \
      --n-samples-final 16384 --warmup 60 --progress-every 50 \
      --out valresult_L${L}.json
  echo "PROGRESS vmc L=$L done $(date -u +%FT%TZ)"
done
echo "PROGRESS validate done $(date -u +%FT%TZ)"
