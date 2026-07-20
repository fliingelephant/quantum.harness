#!/bin/bash
set -euo pipefail

REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--mcrg"
ENV_FILE="${REMOTE_REPO}/scripts/ising-2d-onsager--mcrg_env-${SLURM_JOB_NAME}.env"
source "${ENV_FILE}"
RUN_DIR="${CELL_ROOT}/${RUN_ID}"
RESULT_DIR="${REMOTE_REPO}/results/${RUN_ID}"
mkdir -p "${CELL_ROOT}" "${RUN_DIR}" "${RESULT_DIR}"
cp "${REMOTE_REPO}/scripts/ising-2d-onsager--mcrg_pyproject.toml" "${CELL_ROOT}/pyproject.toml"
cp "${REMOTE_REPO}/scripts/ising-2d-onsager--mcrg_vmcrg.py" "${RUN_DIR}/vmcrg.py"
cd "${CELL_ROOT}"
export UV_CACHE_DIR="${CELL_ROOT}/.uv-cache"
export JAX_ENABLE_X64=true
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export JAX_PLATFORMS="${JAX_PLATFORM}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
if [[ "${JAX_PLATFORM}" == "cpu" ]]; then
    export XLA_FLAGS="--xla_force_host_platform_device_count=${SLURM_CPUS_PER_TASK:-1}"
fi
if [[ "${UV_EXTRA}" == "none" ]]; then
    SYNC_EXTRA=()
else
    SYNC_EXTRA=(--extra "${UV_EXTRA}")
fi
if [[ ! -x .venv/bin/python ]]; then
    uv sync --python 3.11 "${SYNC_EXTRA[@]}"
else
    uv sync --offline "${SYNC_EXTRA[@]}" || uv sync --python 3.11 "${SYNC_EXTRA[@]}"
fi
cp pyproject.toml uv.lock "${RESULT_DIR}/"
set -o pipefail
PYTHONUNBUFFERED=1 uv run --offline "${SYNC_EXTRA[@]}" python "${RUN_DIR}/vmcrg.py" \
    --size "${L}" --walkers "${WALKERS}" --steps "${STEPS}" \
    --sweeps-per-step "${SWEEPS_PER_STEP}" --measurement-sweeps "${MEASUREMENT_SWEEPS}" \
    --mu "${MU}" --kc "${KC}" --seed "${SEED}" \
    --progress-every "${PROGRESS_EVERY}" --measure-progress-every "${MEASURE_PROGRESS_EVERY}" \
    --output "${RESULT_DIR}/manifest.json" 2>&1 | tee "${RESULT_DIR}/run.log"
