#!/bin/bash
# aklt-chain--qcs frontier fallback on the FREE debug partition (16c, 30-min cap).
export PYTHONUNBUFFERED=1
export JAX_PLATFORMS=cpu
export OMP_NUM_THREADS=1
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--qcs
echo "=== node $(hostname) $(date) cores=${SLURM_CPUS_PER_TASK:-16} ==="
# single large rung: the biggest AKLT chain whose full energy sweep fits the 30-min wall
.venv/bin/python frontier.py \
    --sizes 13312 \
    --workers "${SLURM_CPUS_PER_TASK:-16}" --time-budget-s 1750 --out frontier_13312_manifest.json
echo "=== DONE $(date) ==="
