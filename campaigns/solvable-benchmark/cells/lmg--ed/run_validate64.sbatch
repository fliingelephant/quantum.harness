#!/bin/bash
# lmg--ed 64-bit-solver validation + large-N rate/memory measurement.
# Confirms the numba Sturm bisection (a) reproduces the literal stebz oracle where
# it runs (N<=5e8), (b) stays machine-precision PAST the oracle's int32 wall
# (N=1e9, 3e9) via the z-basis vs x-basis cross-check, and (c) measures the rate
# to fix the frontier N. Sizes straddle the oracle int32 overflow at ~5.37e8.
#SBATCH -J lmg-ed-val64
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
MANIFEST="$WORK/validate64_manifest.jsonl"
rm -f "$MANIFEST"

echo "=== lmg--ed val64 job ${SLURM_JOB_ID:-local} on $(hostname) $(date) ==="
echo "cpus=${SLURM_CPUS_PER_TASK:-?}  mem=${SLURM_MEM_PER_NODE:-?}MB"
python -c "import numpy,scipy,numba; print('numpy',numpy.__version__,'scipy',scipy.__version__,'numba',numba.__version__)"

for N in 100000000 500000000 1000000000; do
  echo "--- N=$N  $(date +%T) ---"
  python lmg_ed_bench.py --N "$N" --h 0.5 --solver sturm --oracle-dir "$ORACLE" --out "$MANIFEST"
done

echo "=== val64 done $(date) ==="
echo "--- MANIFEST ---"
cat "$MANIFEST"
