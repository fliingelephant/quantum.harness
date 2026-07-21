#!/bin/bash
# aklt-chain--qcs frontier: largest-L extensive energy sweep, parallel across cores.
export PYTHONUNBUFFERED=1
export JAX_PLATFORMS=cpu
export OMP_NUM_THREADS=1                 # numpy per-call is tiny; parallelism is across bond chunks
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--qcs
W=${SLURM_CPUS_PER_TASK:-16}             # match worker count to the allocation
echo "=== node $(hostname) $(date) cores=$W ==="
.venv/bin/python frontier.py \
    --sizes 4096 8192 16384 32768 49152 65536 81920 98304 122880 \
    --workers "$W" --time-budget-s 8400 --out frontier_manifest.json
echo "=== DONE $(date) ==="
