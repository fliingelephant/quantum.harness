#!/bin/bash
#SBATCH --job-name=ising2d-qmc
#SBATCH --output=results/ising-2d-onsager--qmc/slurm-%j.out

set -euo pipefail

REPO_ROOT="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--qmc"
ENV_ROOT="${CELL_ROOT}/env"
RUN_ROOT="${CELL_ROOT}/runs/${SLURM_JOB_ID}"
RESULT_ROOT="${REPO_ROOT}/results/ising-2d-onsager--qmc/jobs/${SLURM_JOB_ID}"
JULIA_BIN="${HOME}/.juliaup/bin/julia"

set -a
source "${REPO_ROOT}/scripts/ising-2d-onsager--qmc_active.env"
set +a
mkdir -p "${ENV_ROOT}" "${RUN_ROOT}" "${RESULT_ROOT}" "${REPO_ROOT}/results/ising-2d-onsager--qmc/env"
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot:${HOME}/.julia"
export JULIA_NUM_THREADS=1
export PYTHONUNBUFFERED=1
export ISING_STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

cp "${REPO_ROOT}/scripts/ising-2d-onsager--qmc_Project.toml" "${ENV_ROOT}/Project.toml"
echo "PROGRESS environment-start job=${SLURM_JOB_ID} L=${ISING_L} node=${SLURMD_NODENAME}"
flush_marker="${ENV_ROOT}/.instantiated"
if [[ ! -f "${flush_marker}" ]]; then
    "${JULIA_BIN}" --project="${ENV_ROOT}" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
    touch "${flush_marker}"
fi
"${JULIA_BIN}" --project="${ENV_ROOT}" -e 'using Carlo, StochasticSeriesExpansion, MPI; println("PROGRESS stack-smoke Carlo SSE MPI"); flush(stdout)'
cp "${ENV_ROOT}/Project.toml" "${REPO_ROOT}/results/ising-2d-onsager--qmc/env/Project.toml"
cp "${ENV_ROOT}/Manifest.toml" "${REPO_ROOT}/results/ising-2d-onsager--qmc/env/Manifest.toml"

MPIEXEC="${CELL_ROOT}/depot/bin/mpiexecjl"
if [[ ! -x "${MPIEXEC}" ]]; then
    "${JULIA_BIN}" --project="${ENV_ROOT}" -e 'using MPI; MPI.install_mpiexecjl()'
fi

export ISING_OUTPUT_PREFIX="${RUN_ROOT}/ising_qmc"
export ISING_RESULTS_JSON="${ISING_OUTPUT_PREFIX}.results.json"
export ISING_MANIFEST_JSON="${RESULT_ROOT}/manifest.json"
echo "PROGRESS mpi-chains-start ranks=${SLURM_CPUS_PER_TASK} measurement_target=${ISING_SWEEPS}"
"${MPIEXEC}" -n "${SLURM_CPUS_PER_TASK}" "${JULIA_BIN}" --project="${ENV_ROOT}" \
    "${REPO_ROOT}/scripts/ising-2d-onsager--qmc_ising.jl" run
export ISING_CHAINS_ACTUAL="$(find "${ISING_OUTPUT_PREFIX}.data/task0001" -maxdepth 1 -type f -name 'run*.meas.h5' | wc -l)"
"${JULIA_BIN}" --project="${ENV_ROOT}" \
    "${REPO_ROOT}/scripts/ising-2d-onsager--qmc_extract.jl"
cp "${ISING_RESULTS_JSON}" "${RESULT_ROOT}/ising_qmc.results.json"
cp "${REPO_ROOT}/scripts/ising-2d-onsager--qmc_active.env" "${RESULT_ROOT}/run.env"
cp "${REPO_ROOT}/scripts/ising-2d-onsager--qmc_ising.jl" "${RESULT_ROOT}/ising_qmc.jl"
echo "PROGRESS run-complete job=${SLURM_JOB_ID}"
