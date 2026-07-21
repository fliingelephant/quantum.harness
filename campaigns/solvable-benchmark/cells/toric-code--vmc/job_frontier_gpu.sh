#!/bin/bash
# GPU frontier ladder on an A40. RBMSymm = dense matmuls only (cuBLAS), so cuDNN
# is not exercised. Smoke-checks the device first, then climbs L with multi-seed.
# Incremental partial dumps survive a walltime cut; smallest-first banks each
# converged L. LADDER/iters/seeds via env (defaults tuned for a fast GPU).
set -uo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--vmc
export NETKET_ENABLE_X64=1 JAX_ENABLE_X64=1
unset JAX_PLATFORM_NAME              # let JAX pick the GPU
export PYTHONUNBUFFERED=1
PY=.venv-gpu/bin/python
LADDER="${LADDER:-5 6 7 8}"
NITER="${NITER:-450}"
NSAMP="${NSAMP:-4096}"
ALPHA="${ALPHA:-2}"
NSEEDS="${NSEEDS:-3}"
TAG="${TAG:-gpu}"
NCHAINS="${NCHAINS:-1024}"     # GPU wants wide batches: many chains, few samples/chain
NDISCARD="${NDISCARD:-8}"      # burn-in per chain; small since chains are many

echo "PROGRESS gpu-frontier start $(date -u +%FT%TZ) host=$(hostname) gres=${CUDA_VISIBLE_DEVICES:-?}"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null || true
$PY -c "import jax; print('DEVICES', jax.devices())" || { echo "GPU import FAILED"; exit 3; }
# --var-cap 1e-4: restrict best-state restore to genuinely near-eigenstate params
# (probe L=4: cap 0.02 admitted lucky-low noisy estimates -- train-best 3.3e-3
# vs honest final re-measurement 2.5e-2).
for L in $LADDER; do
  echo "PROGRESS gpu-frontier L=$L start $(date -u +%FT%TZ)"
  $PY toric_vmc.py --L $L --mode vmc --ansatz rbmsymm --dtype complex --sampler local \
      --alpha $ALPHA --n-iter $NITER --lr 0.06 --lr-final 0.006 --n-samples $NSAMP \
      --n-chains $NCHAINS --n-discard $NDISCARD \
      --n-samples-final 16384 --warmup 50 --n-seeds $NSEEDS --var-cap 1e-4 \
      --progress-every 25 --out ${TAG}_L${L}.json \
    && echo "PROGRESS gpu-frontier L=$L done $(date -u +%FT%TZ)" \
    || echo "PROGRESS gpu-frontier L=$L exited nonzero $(date -u +%FT%TZ)"
done
echo "PROGRESS gpu-frontier done $(date -u +%FT%TZ)"
