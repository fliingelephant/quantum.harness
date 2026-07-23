#!/bin/bash
#SBATCH -p i96m3tu
#SBATCH -c 96
#SBATCH -t 01:02:00
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--ed/out/kif_ed_L18_full-%j.out
set -euo pipefail
CELL=/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--ed
REPO=/hpc2hdd/home/hzhou361/quantum.harness
export NUMBA_NUM_THREADS=96
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMBA_CACHE_DIR=$CELL/numba_cache
mkdir -p $CELL/out $CELL/numba_cache
echo "[sbatch] host=$(hostname) partition=i96m3tu cpus=$SLURM_CPUS_PER_TASK tag=kif_ed_L18_full start=$(date -Is)"
srun --unbuffered $CELL/.venv/bin/python $REPO/scripts/kicked_ising_floquet_ed_sff.py \
    --L 18 --nreal 9 --tmax 5 --seed 7 --b pi/4 \
    --nthreads $SLURM_CPUS_PER_TASK --label kif_ed_L18_full --progress-every 1 \
    --out $CELL/out/kif_ed_L18_full.json
echo "[sbatch] end=$(date -Is)"
