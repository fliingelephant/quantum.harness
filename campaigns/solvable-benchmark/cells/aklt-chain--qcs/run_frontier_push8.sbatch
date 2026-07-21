#!/bin/bash
# aklt-chain--qcs frontier PUSH (8-core re-shape): i64m512u accepts 8c jobs where 16c
# Priority-starved for 2h. Ladder with per-rung manifest banking; 3h wall, 9900s budget.
export PYTHONUNBUFFERED=1
export JAX_PLATFORMS=cpu
export OMP_NUM_THREADS=1                 # parallelism is across bond chunks, not BLAS
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--qcs
W=${SLURM_CPUS_PER_TASK:-8}
echo "=== node $(hostname) $(date) cores=$W ==="
.venv/bin/python frontier.py \
    --sizes 16384 26624 32768 \
    --workers "$W" --time-budget-s 9900 --out frontier_push_manifest.json
echo "=== DONE $(date) ==="
