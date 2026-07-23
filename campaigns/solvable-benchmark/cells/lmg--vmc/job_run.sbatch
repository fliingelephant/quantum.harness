#!/bin/bash
# Fixed sbatch body for the lmg--vmc cell. Resource flags (-p/-t/-c) are added
# by scripts/harness_slurm.sh at submit time. The per-job command sequence lives
# in run_seq.sh (rsynced alongside), so this wrapper never changes.
set -e
NC=${SLURM_CPUS_PER_TASK:-8}
export OMP_NUM_THREADS=$NC MKL_NUM_THREADS=$NC OPENBLAS_NUM_THREADS=$NC
export PYTHONUNBUFFERED=1
cd "$HOME/harness-runs/lmg--vmc"
source .venv/bin/activate
echo "[sbatch] host=$(hostname) cpus=$NC job=$SLURM_JOB_ID $(date -Is)"
python -c "import jax; print('[sbatch] jax devices', jax.devices())"
bash run_seq.sh
echo "[sbatch] DONE $(date -Is)"
