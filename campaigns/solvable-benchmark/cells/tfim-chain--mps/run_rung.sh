#!/usr/bin/env bash
set -euo pipefail

D="${1:?usage: run_rung.sh D}"
SLUG="tfim-chain--mps"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"
OUT_DIR="${REMOTE_REPO}/results/${SLUG}/d${D}"
PROJECT_SOURCE="${REMOTE_REPO}/scripts/${SLUG}-Project.toml"
JULIA_SOURCE="${REMOTE_REPO}/scripts/${SLUG}-tfim_mps.jl"

mkdir -p "${ENV_DIR}" "${OUT_DIR}"
: > "${OUT_DIR}/progress.log"
exec > >(tee -a "${OUT_DIR}/progress.log") 2>&1
STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'PROGRESS stage=bootstrap D=%s started=%s\n' "${D}" "${STARTED}"

if [[ ! -f "${ENV_DIR}/Manifest.toml" ]]; then
  cp "${PROJECT_SOURCE}" "${ENV_DIR}/Project.toml"
  export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
  julia --project="${ENV_DIR}" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
fi

export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
export JULIA_NUM_THREADS=1
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"

set +e
stdbuf -oL julia --project="${ENV_DIR}" "${JULIA_SOURCE}" \
  --D "${D}" --output "${OUT_DIR}/rung.json"
JULIA_STATUS="$?"
set -e

ENDED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
REMOTE_HEAD="$(git -C "${REMOTE_REPO}" rev-parse HEAD)"
cp "${ENV_DIR}/Project.toml" "${REMOTE_REPO}/results/${SLUG}/Project.toml"
cp "${ENV_DIR}/Manifest.toml" "${REMOTE_REPO}/results/${SLUG}/Manifest.toml"
printf '{\n  "D": %s,\n  "slurm_job": "%s",\n  "started": "%s",\n  "ended": "%s",\n  "exit_code": %s,\n  "remote_head": "%s"\n}\n' \
  "${D}" "${SLURM_JOB_ID:-unknown}" "${STARTED}" "${ENDED}" "${JULIA_STATUS}" "${REMOTE_HEAD}" > "${OUT_DIR}/job_meta.json"
printf 'PROGRESS stage=finished D=%s ended=%s exit_code=%s\n' "${D}" "${ENDED}" "${JULIA_STATUS}"
exit "${JULIA_STATUS}"

