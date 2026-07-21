#!/usr/bin/env bash
# Cell-private environment bootstrap for kicked-ising-floquet--qcs on hpc2.
# Run once on the login node (internet available). Creates a uv venv with the
# TensorCircuit-NG / JAX (CPU) stack this cell's QCS route needs.
set -euo pipefail
CELL_DIR="/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--qcs"
MIRROR="https://pypi.tuna.tsinghua.edu.cn/simple"

mkdir -p "$CELL_DIR/results" "$CELL_DIR/logs"
cd "$CELL_DIR"
export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null 2>&1 || curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

uv venv --python 3.12 .venv
# CPU stack; tensorcircuit-ng pinned to the campaign's banked version (toric-code--qcs)
uv pip install --python .venv -i "$MIRROR" \
    "numpy" "scipy" "jax" "tensorcircuit-ng==1.8.0" "cotengra" "opt_einsum" "optax"
echo "--- versions ---"
.venv/bin/python -c "import numpy,scipy,jax,tensorcircuit as tc; print('numpy',numpy.__version__,'scipy',scipy.__version__,'jax',jax.__version__,'tc',tc.__version__)"
echo "ENV_READY"
