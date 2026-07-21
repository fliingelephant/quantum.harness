#!/bin/bash
# Build a GPU JAX env (.venv-gpu) for the A40 nodes. RBMSymm uses only dense
# matmuls (cuBLAS) -- no convolutions, so cuDNN is not needed; and pip's
# jax[cuda12] bundles cuDNN anyway (nvidia-cudnn-cu12). Login node = internet OK.
set -e
cd /hpc2hdd/home/hzhou361/harness-runs/toric-code--vmc
uv venv --python 3.12 .venv-gpu
uv pip install --python .venv-gpu/bin/python \
  --index-url https://pypi.tuna.tsinghua.edu.cn/simple \
  netket "jax[cuda12]" optax scipy
echo "GPU_INSTALL_DONE $(date -u +%FT%TZ)"
