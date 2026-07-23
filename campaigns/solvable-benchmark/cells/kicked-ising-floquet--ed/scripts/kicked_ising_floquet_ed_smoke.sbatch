#!/bin/bash
#SBATCH -p debug
#SBATCH -c 16
#SBATCH -t 00:30:00
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--ed/out/smoke-%j.out
set -euo pipefail
CELL=/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--ed
REPO=/hpc2hdd/home/hzhou361/quantum.harness
export NUMBA_NUM_THREADS=$SLURM_CPUS_PER_TASK
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMBA_CACHE_DIR=$CELL/numba_cache
mkdir -p $CELL/out $CELL/numba_cache
PY=$CELL/.venv/bin/python
K=$REPO/scripts/kicked_ising_floquet_ed_sff.py
echo "[smoke] host=$(hostname) cpus=$SLURM_CPUS_PER_TASK start=$(date -Is)"

echo "[smoke] === L=12 self-dual (validate vs BKP 2t-1) ==="
srun --unbuffered $PY $K --L 12 --nreal 100 --tmax 5 --seed 7 --b pi/4 \
    --nthreads $SLURM_CPUS_PER_TASK --label smoke_L12_selfdual --out $CELL/out/smoke_L12_selfdual.json

echo "[smoke] === L=12 control b=pi/5 (validate off-band) ==="
srun --unbuffered $PY $K --L 12 --nreal 100 --tmax 5 --seed 7 --b pi/5 \
    --nthreads $SLURM_CPUS_PER_TASK --label smoke_L12_control --out $CELL/out/smoke_L12_control.json

echo "[smoke] === L=16 self-dual (rate measurement at scale) ==="
srun --unbuffered $PY $K --L 16 --nreal 8 --tmax 5 --seed 7 --b pi/4 \
    --nthreads $SLURM_CPUS_PER_TASK --label smoke_L16_rate --out $CELL/out/smoke_L16_rate.json

echo "[smoke] end=$(date -Is)"
