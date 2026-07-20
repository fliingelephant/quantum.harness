#!/bin/bash
#SBATCH -p a128m512u
#SBATCH -c 128
#SBATCH -t 00:25:00
#SBATCH -o results/bench/slurm-%j.out
# Validation vs the Lieb-Wu oracle + single-node parallel-scaling measurement.
set -e
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
CELL=/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--mf
cd "$CELL"
mkdir -p results/bench
echo "host=$(hostname) date=$(date -Is) SLURM_CPUS=$SLURM_CPUS_ON_NODE"
./venv/bin/python cluster_run.py --mode bench --U 4.0 \
  --workers-list 1,8,16,32,64,96,128 --scale-L 3000000000 \
  --sizes 1000,1000000,1000000000 --sub 65536 \
  --json results/bench/bench.json
echo "BENCH_DONE rc=$?"
