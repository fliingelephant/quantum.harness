#!/usr/bin/env bash
#SBATCH --job-name=aklt-mf
#SBATCH --output=/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mf/slurm-%j.out
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mf
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
L=1000000000
THREADS=16
CHUNK=2000000
DTYPE=complex64
echo "host=$(hostname) L=$L threads=$THREADS chunk=$CHUNK dtype=$DTYPE cpus=$(nproc) start=$(date -Is)"
srun --unbuffered .venv/bin/python -u aklt_mf_frontier.py \
    --L "$L" --threads "$THREADS" --chunk "$CHUNK" --dtype "$DTYPE" \
    --maxit 6 --progress-every 1 --out "result_L${L}.json"
echo "end=$(date -Is)"
