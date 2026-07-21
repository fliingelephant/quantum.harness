#!/bin/bash
# Frontier ladder: RBMSymm VMC climbing L until the walltime cuts it off.
# Smallest-first so each converged L is banked; incremental partial dumps
# (toric_vmc.py writes <out>.partial every progress_every iters) mean even a
# walltime-cut L still yields its best-so-far variational energy. The largest L
# with a converged rel_err is the frontier. LADDER and iters set via env so the
# same script serves the wide-CPU and the debug-fallback submissions.
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1 JAX_PLATFORM_NAME=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-16}"
export PYTHONUNBUFFERED=1
PY=.venv/bin/python
LADDER="${LADDER:-4 5 6}"
NITER="${NITER:-450}"
NSAMP="${NSAMP:-3072}"
ALPHA="${ALPHA:-2}"
NSEEDS="${NSEEDS:-3}"
TAG="${TAG:-frontresult}"

echo "PROGRESS frontier start $(date -u +%FT%TZ) host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} ladder=[$LADDER] niter=$NITER nsamp=$NSAMP alpha=$ALPHA nseeds=$NSEEDS"
for L in $LADDER; do
  echo "PROGRESS frontier L=$L start $(date -u +%FT%TZ)"
  $PY toric_vmc.py --L $L --mode vmc --ansatz rbmsymm --dtype complex --sampler local \
      --alpha $ALPHA --n-iter $NITER --lr 0.06 --lr-final 0.006 --n-samples $NSAMP \
      --n-samples-final 8192 --warmup 50 --n-seeds $NSEEDS --progress-every 25 \
      --out ${TAG}_L${L}.json \
    && echo "PROGRESS frontier L=$L done $(date -u +%FT%TZ)" \
    || echo "PROGRESS frontier L=$L exited nonzero $(date -u +%FT%TZ)"
done
echo "PROGRESS frontier done $(date -u +%FT%TZ)"
