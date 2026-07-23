#!/usr/bin/env bash
#SBATCH --job-name=aklt-mf-val
#SBATCH --output=/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mf/slurm-%j.out
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mf
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
echo "host=$(hostname) cpus=$(nproc) start=$(date -Is)"
PY=.venv/bin/python

echo "=== (a) L=8 ORACLE-SCALE VALIDATION: full physics gates ==="
srun --unbuffered $PY -u aklt_mf.py

echo "=== (b) ENGINE CROSS-VALIDATION + TIMING CALIBRATION (L=1e8, 16 threads) ==="
echo "--- jacobi (validated original) ---"
srun --unbuffered $PY -u aklt_mf_frontier.py --L 100000000 --threads 16 \
    --chunk 2000000 --mode jacobi --maxit 4 --out cal_jacobi_L1e8.json
echo "--- inplace (memory-lean frontier scheme) ---"
srun --unbuffered $PY -u aklt_mf_frontier.py --L 100000000 --threads 16 \
    --chunk 2000000 --mode inplace --maxit 6 --out cal_inplace_L1e8.json
echo "end=$(date -Is)"
