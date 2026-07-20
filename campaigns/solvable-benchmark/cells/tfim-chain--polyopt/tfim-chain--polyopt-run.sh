#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--polyopt"
ENV_ROOT="${CELL_ROOT}/env"
RESULT_ROOT="${REPO_ROOT}/results/${TFIM_RUN}"
JULIA_CMD=("${HOME}/.juliaup/bin/julia" "+1.12")
JOB_LOG="${CELL_ROOT}/job-${SLURM_JOB_ID}.out"

mkdir -p "${ENV_ROOT}" "${RESULT_ROOT}/env"
trap 'cp "${JOB_LOG}" "${RESULT_ROOT}/job.out" 2>/dev/null || true' EXIT
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
export JULIAUP_DEPOT_PATH="${CELL_ROOT}/juliaup"
export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK}"
export JULIA_NUM_PRECOMPILE_TASKS="${SLURM_CPUS_PER_TASK}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK}"
export PYTHONUNBUFFERED=1
export TFIM_OUTPUT_JSON="${RESULT_ROOT}/manifest.json"

if [[ ! -f "${ENV_ROOT}/Project.toml" ]]; then
    cp "${CELL_ROOT}/Project.toml" "${ENV_ROOT}/Project.toml"
fi
if [[ ! -f "${ENV_ROOT}/Manifest.toml" ]] || ! grep -q 'repo-rev = "main"' "${ENV_ROOT}/Manifest.toml"; then
    echo "PROGRESS phase=environment-install-dev-api project=${ENV_ROOT}"
    "${JULIA_CMD[@]}" --project="${ENV_ROOT}" -e \
        'using Pkg; Pkg.add(PackageSpec(url="https://github.com/QuantumSOS/NCTSSoS.jl", rev="main")); Pkg.add(["Clarabel", "JSON", "JuMP"]); Pkg.precompile()'
fi
flush_marker="PROGRESS phase=environment-ready project=${ENV_ROOT}"
echo "${flush_marker}"
cp "${ENV_ROOT}/Project.toml" "${RESULT_ROOT}/env/Project.toml"
cp "${ENV_ROOT}/Manifest.toml" "${RESULT_ROOT}/env/Manifest.toml"

if [[ "${TFIM_ROUTE:-sparse}" == "translation" ]]; then
    ENTRYPOINT="tfim_polyopt_translation.jl"
else
    ENTRYPOINT="tfim_polyopt.jl"
fi
"${JULIA_CMD[@]}" --project="${ENV_ROOT}" "${CELL_ROOT}/${ENTRYPOINT}"
cp "${CELL_ROOT}/tfim_polyopt.jl" "${RESULT_ROOT}/tfim_polyopt.jl"
cp "${CELL_ROOT}/tfim_polyopt_translation.jl" "${RESULT_ROOT}/tfim_polyopt_translation.jl"
cp "${CELL_ROOT}/tfim-chain--polyopt-run.sh" "${RESULT_ROOT}/tfim-chain--polyopt-run.sh"
echo "PROGRESS phase=run-complete size=${TFIM_L} order=${TFIM_ORDER} job=${SLURM_JOB_ID}"
