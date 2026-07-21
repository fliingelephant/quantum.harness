#!/bin/bash
# aklt-chain--qcs frontier, 1-hour wall (backfill-friendly), 16 cores.
export PYTHONUNBUFFERED=1
export JAX_PLATFORMS=cpu
export OMP_NUM_THREADS=1
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--qcs
W=${SLURM_CPUS_PER_TASK:-16}
echo "=== node $(hostname) $(date) cores=$W ==="
.venv/bin/python frontier.py \
    --sizes 4096 8192 16384 24576 32768 40960 49152 \
    --workers "$W" --time-budget-s 3150 --out frontier_manifest.json
echo "=== DONE $(date) ==="
