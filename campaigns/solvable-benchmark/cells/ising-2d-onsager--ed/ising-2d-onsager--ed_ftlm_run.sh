#!/bin/bash
set -euo pipefail

CELL_SLUG="ising-2d-onsager--ed"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${CELL_SLUG}"
PROJECT_DIR="${CELL_ROOT}/python-project"
VENV_DIR="${CELL_ROOT}/.venv"
UV_CACHE_DIR="${CELL_ROOT}/uv-cache"
RUN_SPEC="${HARNESS_RUN_SPEC:?HARNESS_RUN_SPEC is required}"
TASK_ID="${SLURM_ARRAY_TASK_ID:-1}"
RUN_NAME="$(basename "$(dirname "$RUN_SPEC")")"
CELL_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["cell_id"])' "$RUN_SPEC" "$TASK_ID")"
L="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["params"]["L"])' "$RUN_SPEC" "$TASK_ID")"
OUTPUT_DIR="results/${RUN_NAME}/cells/${CELL_ID}"

mkdir -p "$PROJECT_DIR" "$UV_CACHE_DIR" "$OUTPUT_DIR"
echo "PROGRESS stage=env_start L=$L env=$VENV_DIR"
cp "scripts/ising-2d-onsager--ed_pyproject.toml" "$PROJECT_DIR/pyproject.toml"
export UV_CACHE_DIR
export UV_PROJECT_ENVIRONMENT="$VENV_DIR"
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"

uv sync --project "$PROJECT_DIR" --python 3.12
cp "$PROJECT_DIR/pyproject.toml" "$OUTPUT_DIR/pyproject.toml"
cp "$PROJECT_DIR/uv.lock" "$OUTPUT_DIR/uv.lock"
uv pip freeze --python "$VENV_DIR/bin/python" > "$OUTPUT_DIR/requirements-lock.txt"
echo "PROGRESS stage=env_ready python=$($VENV_DIR/bin/python --version) threads=$OMP_NUM_THREADS"

"$VENV_DIR/bin/python" "scripts/ising-2d-onsager--ed_ising_ftlm.py" \
    --run-spec "$RUN_SPEC" \
    --task-index "$TASK_ID" \
    --output-dir "$OUTPUT_DIR"

echo "PROGRESS stage=manifest_ready path=$OUTPUT_DIR/manifest.json"
