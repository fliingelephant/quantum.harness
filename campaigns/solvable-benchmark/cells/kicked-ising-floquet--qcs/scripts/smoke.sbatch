#!/bin/bash
# Cluster env+method validation and rate probe for kicked-ising-floquet--qcs.
#  (a) selfcheck: transfer-matrix tr U_F^t == TensorCircuit-NG circuit == oracle SFF (L=8)
#  (b) oracle-scale validation rung: route-A MC vs exact Tr[T2^L] at L=10
#  (c) rate probe: single-core throughput at L=1e6 -> project frontier core-hours
#SBATCH --job-name=kif-smoke
#SBATCH --output=/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--qcs/logs/smoke-%j.out
set -euo pipefail
CELL="/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--qcs"
cd "$CELL"
source .venv/bin/activate
export PYTHONUNBUFFERED=1 JAX_PLATFORMS=cpu OMP_NUM_THREADS=1
NC="${SLURM_CPUS_PER_TASK:-8}"
echo "=== node $(hostname)  cpus=$NC  $(date -u +%FT%TZ) ==="

echo "=== (a) selfcheck L=8 (tc-circuit vs transfer-matrix vs oracle) ==="
python -u scripts/kif_sff.py selfcheck --L 8 --nreal 2000 --seed 7

echo "=== (b) validation rung L=10, nreal=4000 ==="
python -u scripts/kif_sff.py run --L 10 --nreal 4000 --ts 1 2 3 4 5 --seed 7 \
    --workers "$NC" --wave 1000 --out results/run-L10.json

echo "=== (c) rate probe: L=1e6 nreal=$NC (1 realization/core) single wave ==="
python -u scripts/kif_sff.py run --L 1000000 --nreal "$NC" --ts 1 2 3 4 5 --seed 11 \
    --workers "$NC" --wave "$NC" --out results/probe-L1e6.json
echo "=== SMOKE DONE $(date -u +%FT%TZ) ==="
