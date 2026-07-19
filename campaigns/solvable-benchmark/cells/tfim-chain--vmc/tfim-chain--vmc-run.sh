#!/usr/bin/env bash
set -euo pipefail

CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--vmc"
UV_CACHE_DIR="/hpc2hdd/home/hzhou361/harness-runs/.uv-cache"
export UV_CACHE_DIR
export PYTHONUNBUFFERED=1
export JAX_PLATFORM_NAME=cpu
export JAX_ENABLE_X64=true
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"

mkdir -p "$CELL_ROOT" "$UV_CACHE_DIR"
if [[ ! -f "$CELL_ROOT/pyproject.toml" ]]; then
  cp "$CELL_ROOT/tfim-chain--vmc-pyproject.toml" "$CELL_ROOT/pyproject.toml"
fi
if [[ ! -f "$CELL_ROOT/uv.lock" ]]; then
  echo "PROGRESS phase=env_lock project=$CELL_ROOT" >&2
  uv lock --project "$CELL_ROOT"
fi
echo "PROGRESS phase=env_sync project=$CELL_ROOT" >&2
uv sync --project "$CELL_ROOT" --frozen --no-install-project

RUN_DIR="$({ python3 - "$HARNESS_RUN_SPEC" <<'PY'
import json
import sys

print(json.load(open(sys.argv[1]))["run_dir"])
PY
})"
mkdir -p "$RUN_DIR/environment"
cp "$CELL_ROOT/pyproject.toml" "$RUN_DIR/environment/pyproject.toml"
cp "$CELL_ROOT/uv.lock" "$RUN_DIR/environment/uv.lock"
"$CELL_ROOT/.venv/bin/python" -m pip freeze > "$RUN_DIR/environment/requirements.txt" 2>/dev/null || \
  uv pip freeze --python "$CELL_ROOT/.venv/bin/python" > "$RUN_DIR/environment/requirements.txt"

"$CELL_ROOT/.venv/bin/python" -c 'import jax, netket; print("ENV_READY", netket.__version__, jax.devices(), flush=True)'
exec "$CELL_ROOT/.venv/bin/python" -u "$CELL_ROOT/tfim_vmc.py"
