#!/bin/bash
# lmg--ed scaling + bug-gate + rate/memory measurement.
# Bug gate: N=100 (oracle-scale) must match the oracle to ~machine precision.
# Rate/memory: O(N) wall + peak-RSS coefficients across N=1e2..1e9 to project
# the memory-bound frontier (D=N+1 linear -> not Hilbert-space-bound).
#SBATCH -J lmg-ed-scale
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/lmg--ed/slurm-%j.out
set -euo pipefail
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
export MKL_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}

WORK=/hpc2hdd/home/hzhou361/harness-runs/lmg--ed
ORACLE=/hpc2hdd/home/hzhou361/quantum.harness/.knowledge/solvable
cd "$WORK"
source .venv/bin/activate
MANIFEST="$WORK/scaling_manifest.jsonl"
rm -f "$MANIFEST"

echo "=== lmg--ed scaling job ${SLURM_JOB_ID:-local} on $(hostname) $(date) ==="
echo "cpus=${SLURM_CPUS_PER_TASK:-?}  mem=${SLURM_MEM_PER_NODE:-?}MB  partition=${SLURM_JOB_PARTITION:-?}"
python -c "import numpy,scipy; print('numpy',numpy.__version__,'scipy',scipy.__version__)"

for N in 100 1000 10000 100000 1000000 10000000 100000000 300000000 1000000000; do
  echo "--- N=$N  $(date +%T) ---"
  python lmg_ed_bench.py --N "$N" --h 0.5 --oracle-dir "$ORACLE" --out "$MANIFEST"
done

echo "=== scaling done $(date) ==="
echo "--- MANIFEST ---"
cat "$MANIFEST"
