#!/bin/bash
# Production run for kicked-ising-floquet--qcs.
#  (1) selfcheck: transfer-matrix tr U_F^t == TensorCircuit-NG circuit == oracle SFF (L=8)
#  (2) GENUINE per-realization circuit simulation (route-A, real core-hours) at its
#      float64-stable frontier L=1e3,1e4,3e4 -> MC K(t) vs exact Tr[T2^L]
#  (3) EXACT dual-unitary space-time contraction Tr[T2^L] (headline "largest size"):
#      L = 1e2,1e4,1e6,1e8,1e9 -> K(t) exact vs BKP 2t-1 (rel_err = pure float rounding)
#SBATCH --job-name=kif-prod
#SBATCH --output=/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--qcs/logs/prod-%j.out
set -euo pipefail
CELL="/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--qcs"
cd "$CELL"
source .venv/bin/activate
export PYTHONUNBUFFERED=1 JAX_PLATFORMS=cpu OMP_NUM_THREADS=1
NC="${SLURM_CPUS_PER_TASK:-32}"
echo "=== node $(hostname)  cpus=$NC  job=$SLURM_JOB_ID  $(date -u +%FT%TZ) ==="

echo "=== (1) selfcheck L=8 ==="
python -u scripts/kif_sff.py selfcheck --L 8 --nreal 2000 --seed 7

echo "=== (2) genuine route-A ladder (real compute) ==="
for L in 1000 10000 30000; do
  echo "--- route-A L=$L nreal=4096 ---"
  python -u scripts/kif_sff.py run --L "$L" --nreal 4096 --ts 1 2 3 4 5 --seed 7 \
      --workers "$NC" --wave 256 --out "results/routeA-L${L}.json"
done

echo "=== (3) exact dual-unitary contraction ladder (headline) ==="
python -u scripts/kif_sff.py exact --Ls 100 10000 1000000 100000000 1000000000 \
    --ts 1 2 3 4 5 --out results/exact-ladder.json

echo "=== PROD DONE $(date -u +%FT%TZ) ==="
