#!/bin/bash
# Job B2: N=16384 frontier attempt. Warm-start from converged N=1024 symmref
# params (N-transferable by construction) + polarized chains; sweep_size=N/4;
# 2048 opt samples (SR sample-space still > 1185 params), 16384-sample final.
set -e
NC=${SLURM_CPUS_PER_TASK:-16}
export OMP_NUM_THREADS=$NC MKL_NUM_THREADS=$NC OPENBLAS_NUM_THREADS=$NC
export PYTHONUNBUFFERED=1
cd "$HOME/harness-runs/lmg--vmc"
source .venv/bin/activate
echo "[sbatch] host=$(hostname) cpus=$NC job=$SLURM_JOB_ID $(date -Is)"
set -x
python lmg_vmc.py --N 16384 --ansatz symmref --op fused --sweep_size 4096 \
  --init_params pf1024.mpack --polarize 0.93 \
  --n_iter 105 --n_samples 2048 --n_chains 32 --lr 0.03 --lr_final 0.004 \
  --diag_shift 0.01 --progress_every 15 --n_samples_final 16384 \
  --save_params pf16384.mpack --out front_N16384.json
set +x
echo "[sbatch] DONE $(date -Is)"
