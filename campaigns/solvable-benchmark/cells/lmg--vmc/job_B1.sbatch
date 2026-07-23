#!/bin/bash
# Job B1: frontier ladder at sweep_size = N/4 (measured m-decorrelation length).
# (a) N=1024 -- direct A/B against the banked full-sweep N=1024 (rel_err 3.0e-7):
#     energies must agree within error bars and tau_corr must stay O(1).
# (b) N=4096, (c) N=8192 -- cold, full 150-iter protocol. Ascending: each size
# banks its JSON before the next starts.
set -e
NC=${SLURM_CPUS_PER_TASK:-16}
export OMP_NUM_THREADS=$NC MKL_NUM_THREADS=$NC OPENBLAS_NUM_THREADS=$NC
export PYTHONUNBUFFERED=1
cd "$HOME/harness-runs/lmg--vmc"
source .venv/bin/activate
echo "[sbatch] host=$(hostname) cpus=$NC job=$SLURM_JOB_ID $(date -Is)"
set -x
python lmg_vmc.py --N 1024 --ansatz symmref --op fused --sweep_size 256 \
  --n_iter 150 --n_samples 4096 --n_chains 32 --lr 0.05 --lr_final 0.005 \
  --diag_shift 0.01 --progress_every 25 --out sw_N1024.json
python lmg_vmc.py --N 4096 --ansatz symmref --op fused --sweep_size 1024 \
  --n_iter 150 --n_samples 4096 --n_chains 32 --lr 0.05 --lr_final 0.005 \
  --diag_shift 0.01 --progress_every 25 --save_params pf4096.mpack --out conv_N4096.json
python lmg_vmc.py --N 8192 --ansatz symmref --op fused --sweep_size 2048 \
  --n_iter 150 --n_samples 4096 --n_chains 32 --lr 0.05 --lr_final 0.005 \
  --diag_shift 0.01 --progress_every 25 --save_params pf8192.mpack --out conv_N8192.json
set +x
echo "[sbatch] DONE $(date -Is)"
