#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
L="${2:?L required}"
BETA="${3:?beta required}"
TAUS="${4:?comma-separated taus required}"
DCS="${5:?comma-separated Dcs required}"

SLUG="hubbard-1d-lieb-wu--ltrg"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"
RUN_DIR="${CELL_ROOT}/runs/${RUN}"
OUT_DIR="${REMOTE_REPO}/results/${RUN}"

mkdir -p "${ENV_DIR}" "${RUN_DIR}" "${OUT_DIR}/environment"
: > "${RUN_DIR}/progress.log"
exec > >(tee -a "${RUN_DIR}/progress.log" "${OUT_DIR}/progress.log") 2>&1
STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'PROGRESS stage=bootstrap run=%s L=%s beta=%s started=%s\n' "${RUN}" "${L}" "${BETA}" "${STARTED}"

cp "${CELL_ROOT}/Project.toml" "${ENV_DIR}/Project.toml"
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
printf 'PROGRESS stage=env-instantiate project=%s\n' "${ENV_DIR}"
julia --project="${ENV_DIR}" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
julia --project="${ENV_DIR}" -e 'using ITensors; println("ENV_READY ITensors=", pkgversion(ITensors)); flush(stdout)'

export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"

set +e
stdbuf -oL julia --project="${ENV_DIR}" "${CELL_ROOT}/hubbard_ltrg.jl" \
  --L "${L}" \
  --beta "${BETA}" \
  --taus "${TAUS}" \
  --dcs "${DCS}" \
  --t 1.0 \
  --U 4.0 \
  --cutoff 1e-12 \
  --output "${RUN_DIR}/rung.json" \
  --grid "${RUN_DIR}/grid.csv"
JULIA_STATUS="$?"
set -e

ENDED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
cp "${ENV_DIR}/Project.toml" "${OUT_DIR}/environment/Project.toml"
cp "${ENV_DIR}/Manifest.toml" "${OUT_DIR}/environment/Manifest.toml"
[[ -f "${RUN_DIR}/rung.json" ]] && cp "${RUN_DIR}/rung.json" "${OUT_DIR}/rung.json"
[[ -f "${RUN_DIR}/grid.csv" ]] && cp "${RUN_DIR}/grid.csv" "${OUT_DIR}/grid.csv"
printf '{\n  "run": "%s",\n  "L": %s,\n  "beta": %s,\n  "taus": "%s",\n  "Dcs": "%s",\n  "slurm_job": %s,\n  "started": "%s",\n  "ended": "%s",\n  "exit_code": %s\n}\n' \
  "${RUN}" "${L}" "${BETA}" "${TAUS}" "${DCS}" "${SLURM_JOB_ID:-0}" "${STARTED}" "${ENDED}" "${JULIA_STATUS}" > "${OUT_DIR}/job_meta.json"
printf 'PROGRESS stage=finished run=%s L=%s ended=%s exit_code=%s\n' "${RUN}" "${L}" "${ENDED}" "${JULIA_STATUS}"
exit "${JULIA_STATUS}"
