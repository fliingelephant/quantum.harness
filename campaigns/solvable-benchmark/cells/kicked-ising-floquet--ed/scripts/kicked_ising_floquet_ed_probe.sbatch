#!/bin/bash
#SBATCH -p i96m3tu
#SBATCH -c 96
#SBATCH -t 00:30:00
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--ed/out/probe-%j.out
set -euo pipefail
CELL=/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--ed
REPO=/hpc2hdd/home/hzhou361/quantum.harness
export NUMBA_NUM_THREADS=96
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMBA_CACHE_DIR=$CELL/numba_cache
mkdir -p $CELL/out $CELL/numba_cache
PY=$CELL/.venv/bin/python
K=$REPO/scripts/kicked_ising_floquet_ed_sff.py
echo "[probe] host=$(hostname) cpus=$SLURM_CPUS_PER_TASK start=$(date -Is)"

# core-scaling at L=16 on one node (full bandwidth) -> find saturation point Nc*
for NT in 16 32 64 96; do
  echo "[probe] === L=16 nthreads=$NT (scaling) ==="
  srun --unbuffered $PY $K --L 16 --nreal 5 --tmax 5 --seed 7 --b pi/4 \
      --nthreads $NT --label probe_L16_nt$NT --out $CELL/out/probe_L16_nt$NT.json
done

# frontier-scale absolute rate, bracketing the likely saturation core count
echo "[probe] === L=18 nthreads=96 (frontier-scale rate) ==="
srun --unbuffered $PY $K --L 18 --nreal 2 --tmax 5 --seed 7 --b pi/4 \
    --nthreads 96 --label probe_L18_nt96 --out $CELL/out/probe_L18_nt96.json
echo "[probe] === L=18 nthreads=32 (frontier-scale rate) ==="
srun --unbuffered $PY $K --L 18 --nreal 2 --tmax 5 --seed 7 --b pi/4 \
    --nthreads 32 --label probe_L18_nt32 --out $CELL/out/probe_L18_nt32.json

echo "[probe] end=$(date -Is)"
