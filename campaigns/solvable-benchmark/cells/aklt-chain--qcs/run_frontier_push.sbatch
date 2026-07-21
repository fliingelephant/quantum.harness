#!/bin/bash
# aklt-chain--qcs frontier PUSH: 3h ladder beyond L=13312 on a 16-core allocation.
# Per-rung incremental manifest writes => a wall-kill still banks completed rungs.
export PYTHONUNBUFFERED=1
export JAX_PLATFORMS=cpu
export OMP_NUM_THREADS=1                 # parallelism is across bond chunks, not BLAS
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--qcs
W=${SLURM_CPUS_PER_TASK:-16}
echo "=== node $(hostname) $(date) cores=$W ==="
.venv/bin/python frontier.py \
    --sizes 16384 32768 40960 \
    --workers "$W" --time-budget-s 9900 --out frontier_push_manifest.json
echo "=== DONE $(date) ==="
