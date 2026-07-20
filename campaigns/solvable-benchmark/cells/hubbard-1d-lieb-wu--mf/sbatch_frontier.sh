#!/bin/bash
#SBATCH -p a128m512u
#SBATCH -c 64
#SBATCH -t 01:30:00
#SBATCH -o results/frontier/slurm-%j.out
# Largest-size SDW-UHF: full self-consistent solve over an L=2.2e12-point BZ mesh.
# -c 64 keeps core-hours = 64 * elapsed; -t 01:30 hard-caps the run at 96 core-h
# (< 100 cap). Expected: 5 Newton + 1 energy pass ~= 6 BZ passes ~1.1 h ~72 core-h.
set -e
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
CELL=/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--mf
cd "$CELL"
mkdir -p results/frontier
echo "host=$(hostname) date=$(date -Is) SLURM_JOB_ID=$SLURM_JOB_ID SLURM_CPUS=$SLURM_CPUS_ON_NODE"
./venv/bin/python cluster_run.py --mode frontier --U 4.0 \
  --L 2.2e12 --workers 64 --sub 65536 --max-iter 6 \
  --json results/frontier/frontier.json
echo "FRONTIER_DONE rc=$?"
