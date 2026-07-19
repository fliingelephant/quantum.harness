#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 4 ]]; then
    echo "usage: $0 <env-file> <partition> <walltime> <cpus>" >&2
    exit 2
fi

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${CELL_DIR}/../../../.." && pwd)"
ENV_FILE="$1"
PARTITION="$2"
WALLTIME="$3"
CPUS="$4"
REMOTE_REPO="hpc2:/hpc2hdd/home/hzhou361/quantum.harness"

rsync -az "${CELL_DIR}/Project.toml" "${REMOTE_REPO}/scripts/ising-2d-onsager--qmc_Project.toml"
rsync -az "${CELL_DIR}/ising_qmc.jl" "${REMOTE_REPO}/scripts/ising-2d-onsager--qmc_ising.jl"
rsync -az "${CELL_DIR}/extract_results.jl" "${REMOTE_REPO}/scripts/ising-2d-onsager--qmc_extract.jl"
rsync -az "${CELL_DIR}/ising-2d-onsager--qmc_run.sbatch" "${REMOTE_REPO}/scripts/ising-2d-onsager--qmc_run.sbatch"
rsync -az "${CELL_DIR}/${ENV_FILE}" "${REMOTE_REPO}/scripts/ising-2d-onsager--qmc_active.env"

cd "${REPO_ROOT}"
scripts/harness_slurm.sh submit \
    --script scripts/ising-2d-onsager--qmc_run.sbatch \
    --partition "${PARTITION}" --time "${WALLTIME}" --cpus "${CPUS}"
