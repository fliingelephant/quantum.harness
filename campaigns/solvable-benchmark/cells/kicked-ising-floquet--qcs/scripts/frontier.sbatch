#!/bin/bash
# Frontier ladder for kicked-ising-floquet--qcs: genuine per-realization circuit
# simulation (route-A, cost ∝ nreal·L) of the self-dual kicked-Ising SFF at large L.
# Rungs are baked below as "L:nreal" (edited per submission). Each writes a manifest.
#SBATCH --job-name=kif-frontier
#SBATCH --output=/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--qcs/logs/frontier-%j.out
set -euo pipefail
CELL="/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--qcs"
cd "$CELL"
source .venv/bin/activate
export PYTHONUNBUFFERED=1 JAX_PLATFORMS=cpu OMP_NUM_THREADS=1
NC="${SLURM_CPUS_PER_TASK:-64}"
echo "=== node $(hostname)  cpus=$NC  job=$SLURM_JOB_ID  $(date -u +%FT%TZ) ==="

# baked rungs (L:nreal); wave = NC (one realization per core per wave, live progress)
RUNGS="${KIF_RUNGS:-10000000:128}"
for rung in $RUNGS; do
  L="${rung%%:*}"; NR="${rung##*:}"
  echo "=== RUNG L=$L nreal=$NR  $(date -u +%FT%TZ) ==="
  python -u scripts/kif_sff.py run --L "$L" --nreal "$NR" --ts 1 2 3 4 5 --seed 7 \
      --workers "$NC" --wave "$NC" --out "results/run-L${L}-n${NR}.json"
done
echo "=== FRONTIER DONE $(date -u +%FT%TZ) ==="
