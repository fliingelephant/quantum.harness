#!/bin/bash
#SBATCH --job-name=tfim-mcrg
#SBATCH --output=results/tfim-chain--mcrg/slurm-%j.out

set -euo pipefail

REPO_ROOT="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--mcrg"
ENV_ROOT="${CELL_ROOT}/env"
RUN_ROOT="${CELL_ROOT}/runs/${SLURM_JOB_ID}"
RESULT_ROOT="${REPO_ROOT}/results/tfim-chain--mcrg/jobs/${SLURM_JOB_ID}"
UV_BIN="${HOME}/.local/bin/uv"

source "${REPO_ROOT}/scripts/tfim-chain--mcrg_active.env"
mkdir -p "${ENV_ROOT}" "${RUN_ROOT}" "${RESULT_ROOT}" "${REPO_ROOT}/results/tfim-chain--mcrg/env"
export PYTHONUNBUFFERED=1
export TFIM_MCRG_STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
export XLA_PYTHON_CLIENT_PREALLOCATE=false
export JAX_PLATFORMS=cpu
export TFIM_MCRG_JAX_EXTRA=cpu
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK}"

echo "PROGRESS environment-start job=${SLURM_JOB_ID} L=${TFIM_MCRG_L} node=${SLURMD_NODENAME}"
if [[ ! -x "${ENV_ROOT}/bin/python" ]]; then
    "${UV_BIN}" venv --python 3.12 "${ENV_ROOT}"
fi
if ! "${ENV_ROOT}/bin/python" -c 'import jax' >/dev/null 2>&1; then
    "${UV_BIN}" pip install --python "${ENV_ROOT}/bin/python" jax
fi
"${UV_BIN}" pip freeze --python "${ENV_ROOT}/bin/python" > "${ENV_ROOT}/requirements.lock"
cp "${ENV_ROOT}/requirements.lock" "${REPO_ROOT}/results/tfim-chain--mcrg/env/requirements-cpu.lock"
"${ENV_ROOT}/bin/python" -c 'import jax, platform; print("PROGRESS jax-smoke", jax.__version__, jax.devices(), platform.python_version(), flush=True)'

"${ENV_ROOT}/bin/python" "${REPO_ROOT}/scripts/tfim-chain--mcrg_mcrg.py" \
    --L "${TFIM_MCRG_L}" \
    --mode "${TFIM_MCRG_MODE}" \
    --walkers "${TFIM_MCRG_WALKERS}" \
    --min-opt-steps "${TFIM_MCRG_MIN_OPT_STEPS}" \
    --max-opt-steps "${TFIM_MCRG_MAX_OPT_STEPS}" \
    --thermal-sweeps "${TFIM_MCRG_THERMAL_SWEEPS}" \
    --measure-sweeps "${TFIM_MCRG_MEASURE_SWEEPS}" \
    --output "${RESULT_ROOT}/manifest.json"

cp "${REPO_ROOT}/scripts/tfim-chain--mcrg_active.env" "${RESULT_ROOT}/run.env"
cp "${REPO_ROOT}/scripts/tfim-chain--mcrg_mcrg.py" "${RESULT_ROOT}/mcrg_tfim.py"
echo "PROGRESS artifact=${RESULT_ROOT}/manifest.json"
