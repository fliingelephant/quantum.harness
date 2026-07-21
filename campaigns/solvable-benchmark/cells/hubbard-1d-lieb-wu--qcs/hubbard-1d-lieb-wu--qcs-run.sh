#!/usr/bin/env bash
set -euo pipefail

CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--qcs"
export PATH="$HOME/.local/bin:$PATH"
export UV_CACHE_DIR="$HOME/.cache/uv"
export UV_PYTHON_INSTALL_DIR="$CELL_ROOT/python"
export JAX_ENABLE_X64=true
export JAX_PLATFORM_NAME=cpu
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export XLA_FLAGS="--xla_cpu_multi_thread_eigen=true intra_op_parallelism_threads=${SLURM_CPUS_PER_TASK:-1}"

mkdir -p "$CELL_ROOT"
if [[ ! -x "$CELL_ROOT/.venv/bin/python" ]]; then
  echo "PROGRESS environment-create root=$CELL_ROOT"
  uv lock --project "$CELL_ROOT"
  uv sync --project "$CELL_ROOT" --locked --python 3.11
fi
"$CELL_ROOT/.venv/bin/python" -c 'import jax; import tensorcircuit as tc; print("PROGRESS stack-smoke", jax.devices(), tc.__version__, flush=True)'
uv pip freeze --python "$CELL_ROOT/.venv/bin/python" > "$CELL_ROOT/requirements.lock.txt"
cp "$CELL_ROOT/pyproject.toml" "$(dirname "$QCS_RUN_SPEC")/pyproject.toml.remote" 2>/dev/null || true
cp "$CELL_ROOT/uv.lock" "$(dirname "$QCS_RUN_SPEC")/uv.lock" 2>/dev/null || true
cp "$CELL_ROOT/requirements.lock.txt" "$(dirname "$QCS_RUN_SPEC")/requirements.lock.txt" 2>/dev/null || true
"$CELL_ROOT/.venv/bin/python" "$CELL_ROOT/hubbard_qcs.py"
