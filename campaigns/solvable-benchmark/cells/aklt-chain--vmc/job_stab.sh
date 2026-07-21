#!/bin/bash
# Stability probe: which SR variant survives the cluster JAX 0.10.2 at L=8?
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-16}" PYTHONUNBUFFERED=1
PY=.venv/bin/python
echo "PROGRESS stab start $(date -u +%FT%TZ) host=$(hostname)"
B="--L 8 --mode vmc --ansatz rbmmultival --dtype complex --alpha 2 --sampler exchange --sector sz0 \
   --optimizer sr --n-samples 3072 --n-iter 250 --progress-every 50 --warmup-steps 30"
echo "PROGRESS S1 non-holomorphic lr.01"
$PY aklt_vmc.py $B --no-holomorphic --lr 0.01 --lr-final 0.003 --diag-shift 0.1 --diag-shift-final 0.02 --out stab_S1.json
echo "PROGRESS S2 non-holomorphic lr.02"
$PY aklt_vmc.py $B --no-holomorphic --lr 0.02 --lr-final 0.004 --diag-shift 0.1 --diag-shift-final 0.01 --out stab_S2.json
echo "PROGRESS S3 holomorphic diag_scale lr.01"
$PY aklt_vmc.py $B --lr 0.01 --lr-final 0.003 --diag-shift 0.1 --diag-shift-final 0.02 --diag-scale 0.1 --out stab_S3.json
echo "PROGRESS stab done $(date -u +%FT%TZ)"
