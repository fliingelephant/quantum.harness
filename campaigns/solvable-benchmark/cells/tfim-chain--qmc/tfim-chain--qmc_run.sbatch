#!/bin/bash
#SBATCH --job-name=tfim-qmc
#SBATCH --output=results/tfim-chain--qmc/slurm-%j.out

set -euo pipefail

REPO_ROOT="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--qmc"
ENV_ROOT="${CELL_ROOT}/env"
RUN_ROOT="${CELL_ROOT}/runs/${SLURM_JOB_ID}"
RESULT_ROOT="${REPO_ROOT}/results/tfim-chain--qmc/jobs/${SLURM_JOB_ID}"
JULIA_BIN="${HOME}/.juliaup/bin/julia"

source "${REPO_ROOT}/scripts/tfim-chain--qmc_active.env"
mkdir -p "${ENV_ROOT}" "${RUN_ROOT}" "${RESULT_ROOT}" "${REPO_ROOT}/results/tfim-chain--qmc/env"
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
export JULIA_NUM_THREADS=1
export PYTHONUNBUFFERED=1
export TFIM_STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

cp "${REPO_ROOT}/scripts/tfim-chain--qmc_Project.toml" "${ENV_ROOT}/Project.toml"

echo "PROGRESS environment-start job=${SLURM_JOB_ID} L=${TFIM_L} node=${SLURMD_NODENAME}"
"${JULIA_BIN}" --project="${ENV_ROOT}" -e 'using Pkg; Pkg.add(["Carlo", "StochasticSeriesExpansion", "DataFrames", "JSON", "Measurements", "MPI"]); Pkg.precompile()'
cp "${ENV_ROOT}/Project.toml" "${REPO_ROOT}/results/tfim-chain--qmc/env/Project.toml"
cp "${ENV_ROOT}/Manifest.toml" "${REPO_ROOT}/results/tfim-chain--qmc/env/Manifest.toml"

MPIEXEC="${JULIA_DEPOT_PATH}/bin/mpiexecjl"
if [[ ! -x "${MPIEXEC}" ]]; then
    "${JULIA_BIN}" --project="${ENV_ROOT}" -e 'using MPI; MPI.install_mpiexecjl()'
fi

TOTAL_THERMALIZATION="${TFIM_THERMALIZATION}"
export TFIM_SWEEPS=$((TFIM_FINAL_SWEEPS / TFIM_CHUNKS))
export TFIM_THERMALIZATION=$((TOTAL_THERMALIZATION / TFIM_CHUNKS))
for replica in $(seq 1 "${TFIM_CHUNKS}"); do
    export TFIM_OUTPUT_PREFIX="${RUN_ROOT}/tfim_sse_replica_${replica}"
    export TFIM_RESULTS_JSON="${TFIM_OUTPUT_PREFIX}.results.json"
    export TFIM_MANIFEST_JSON="${RESULT_ROOT}/replica_${replica}.json"
    echo "PROGRESS replica-start ${replica}/${TFIM_CHUNKS} sweeps=${TFIM_SWEEPS}"
    "${MPIEXEC}" -n "${SLURM_CPUS_PER_TASK}" "${JULIA_BIN}" --project="${ENV_ROOT}" \
        "${REPO_ROOT}/scripts/tfim-chain--qmc_sse.jl" run
    "${JULIA_BIN}" --project="${ENV_ROOT}" \
        "${REPO_ROOT}/scripts/tfim-chain--qmc_extract.jl"
    cp "${TFIM_RESULTS_JSON}" "${RESULT_ROOT}/tfim_sse_replica_${replica}.results.json"
    echo "PROGRESS replica-complete ${replica}/${TFIM_CHUNKS}"
done

export TFIM_REPLICA_ROOT="${RESULT_ROOT}"
export TFIM_MANIFEST_JSON="${RESULT_ROOT}/manifest.json"
export TFIM_THERMALIZATION="${TOTAL_THERMALIZATION}"
python3 "${REPO_ROOT}/scripts/tfim-chain--qmc_aggregate.py"

cp "${REPO_ROOT}/scripts/tfim-chain--qmc_active.env" "${RESULT_ROOT}/run.env"
cp "${REPO_ROOT}/scripts/tfim-chain--qmc_sse.jl" "${RESULT_ROOT}/tfim_sse.jl"
echo "PROGRESS run-complete job=${SLURM_JOB_ID}"
