#!/bin/bash
# lmg--ed FRONTIER: largest-N collective-block ED (numba-Sturm, int64-clean).
# D = N+1 is linear -> O(N)-wall/memory-bound, NOT Hilbert-space-bound. Value =
# z-basis parity blocks; reference = the oracle's own x-basis collective_block,
# both solved by numba Sturm bisection (no scipy stebz int32 overflow, no stein
# eigenvector). N > 5.37e8 is PAST the literal oracle's int32 wall, so rel_err
# here is the z-basis vs x-basis cross-check of the exact answer.
# Sizes: 1e9 (past-oracle-wall anchor) bisect-up 2e9 frontier via i64m512u backfill (anchor 1e9 ran here in a 25-min slot). Combined rate
# ~0.96 us/spin (measured), sized with margin for large-N memory-bandwidth/NUMA.
#SBATCH -J lmg-ed-frontier
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/lmg--ed/slurm-%j.out
set -euo pipefail
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
export NUMBA_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
export NUMBA_CACHE_DIR=/hpc2hdd/home/hzhou361/harness-runs/lmg--ed/.numba_cache

WORK=/hpc2hdd/home/hzhou361/harness-runs/lmg--ed
ORACLE=/hpc2hdd/home/hzhou361/quantum.harness/.knowledge/solvable
cd "$WORK"
source .venv/bin/activate
MANIFEST="$WORK/frontier_manifest.jsonl"
rm -f "$MANIFEST"

echo "=== lmg--ed FRONTIER job ${SLURM_JOB_ID:-local} on $(hostname) $(date) ==="
echo "cpus=${SLURM_CPUS_PER_TASK:-?}  mem=${SLURM_MEM_PER_NODE:-?}MB  partition=${SLURM_JOB_PARTITION:-?}"
python -c "import numpy,numba; print('numpy',numpy.__version__,'numba',numba.__version__)"

for N in 2000000000; do
  echo "--- N=$N  $(date +%T) ---"
  python lmg_ed_bench.py --N "$N" --h 0.5 --solver sturm --oracle-dir "$ORACLE" --out "$MANIFEST"
done

echo "=== frontier done $(date) ==="
echo "--- MANIFEST ---"
cat "$MANIFEST"
