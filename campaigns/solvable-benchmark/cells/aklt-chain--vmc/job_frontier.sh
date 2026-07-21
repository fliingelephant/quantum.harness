#!/bin/bash
# AKLT VMC frontier ladder (minSR): climb L until walltime cuts it off. Smallest-
# first so every CONVERGED rung banks; incremental partials mean a cut rung still
# yields its best-so-far. The largest rung reaching the ~3e-2 RBMMultiVal plateau
# with low variance is the frontier.
# Recipe (calibration-locked): RBMMultiVal alpha=2 complex, exchange/sz0.
# minSR (VMC_SR use_ntk): solves in the n_samples space -> ~2x cheaper than the
# dense QGT's n_params^3 AND uses the cluster-stable non-holomorphic (jacobian)
# path (plain holomorphic SR NaN-s on JAX 0.10.2; onthefly rejects diag_scale).
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-16}" PYTHONUNBUFFERED=1
PY=.venv/bin/python
LADDER="${LADDER:-16}"
NITER="${NITER:-950}"
echo "PROGRESS frontier start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} ladder=[$LADDER] niter=$NITER"
for L in $LADDER; do
  echo "PROGRESS frontier L=$L start $(date -u +%FT%TZ)"
  $PY aklt_vmc.py --L $L --mode vmc --ansatz rbmmultival --dtype complex --alpha 2 \
    --sampler exchange --sector sz0 --optimizer minsr \
    --lr 0.013 --lr-final 0.005 --warmup-steps 50 --diag-shift 0.13 --diag-shift-final 0.02 \
    --n-samples 1536 --n-samples-final 16384 --n-iter $NITER --n-seeds 1 \
    --progress-every 25 --measure-szsz --out front_L${L}r.json \
    && echo "PROGRESS frontier L=$L done $(date -u +%FT%TZ)" \
    || echo "PROGRESS frontier L=$L nonzero $(date -u +%FT%TZ)"
done
echo "PROGRESS frontier done $(date -u +%FT%TZ)"
