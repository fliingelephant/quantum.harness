#!/bin/bash
# aklt-chain--qcs validation (bug-gate + small-L cross-check) on hpc2 debug partition.
export PYTHONUNBUFFERED=1
export JAX_PLATFORMS=cpu
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--qcs
export HARNESS_ORACLE_DIR=/hpc2hdd/home/hzhou361/quantum.harness/.knowledge/solvable/aklt-chain
echo "=== node $(hostname) $(date) nproc=$(nproc) ==="
echo "--- (1) statevector bug-gate vs oracle (L=8, PBC) ---"
.venv/bin/python validate.py 8
echo "--- (2) MPSCircuit numpy cross-check ladder (e0/szsz/string vs oracle) ---"
.venv/bin/python frontier.py --sizes 16 64 256 1024 --workers 8 --out val_frontier.json
echo "=== DONE $(date) ==="
