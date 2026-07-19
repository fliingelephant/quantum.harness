#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
DC="${2:?Dc required}"
MAX_ROWS="${3:?max rows required}"
DELTA_BETA="${4:-5e-4}"
SIDE_MIN_ROWS="${5:-32}"

SLUG="ising-2d-onsager--ltrg"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"
RUN_DIR="${CELL_ROOT}/runs/${RUN}"
OUT_DIR="${REMOTE_REPO}/results/${RUN}"

mkdir -p "${ENV_DIR}" "${RUN_DIR}" "${OUT_DIR}/environment"
: > "${RUN_DIR}/progress.log"
exec > >(tee -a "${RUN_DIR}/progress.log") 2>&1
STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'PROGRESS stage=bootstrap run=%s Dc=%s max_rows=%s delta_beta=%s side_min_rows=%s started=%s\n' \
  "${RUN}" "${DC}" "${MAX_ROWS}" "${DELTA_BETA}" "${SIDE_MIN_ROWS}" "${STARTED}"

cp "${CELL_ROOT}/Project.toml" "${ENV_DIR}/Project.toml"
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
printf 'PROGRESS stage=env-instantiate project=%s\n' "${ENV_DIR}"
julia --project="${ENV_DIR}" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
julia --project="${ENV_DIR}" -e 'using ITensors; println("ENV_READY ITensors=", pkgversion(ITensors)); flush(stdout)'

export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"

set +e
stdbuf -oL julia --project="${ENV_DIR}" "${CELL_ROOT}/ising_ltrg.jl" \
  --dc "${DC}" \
  --max-rows "${MAX_ROWS}" \
  --min-rows 32 \
  --stable-rows 8 \
  --fixed-point-tol 1e-10 \
  --cutoff 1e-12 \
  --delta-beta "${DELTA_BETA}" \
  --side-min-rows "${SIDE_MIN_ROWS}" \
  --output "${RUN_DIR}/rung.json" \
  --grid "${RUN_DIR}/grid.csv"
JULIA_STATUS="$?"
set -e

ENDED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
cp "${ENV_DIR}/Project.toml" "${OUT_DIR}/environment/Project.toml"
cp "${ENV_DIR}/Manifest.toml" "${OUT_DIR}/environment/Manifest.toml"
cp "${RUN_DIR}/progress.log" "${OUT_DIR}/progress.log"
[[ -f "${RUN_DIR}/rung.json" ]] && cp "${RUN_DIR}/rung.json" "${OUT_DIR}/rung.json"
[[ -f "${RUN_DIR}/grid.csv" ]] && cp "${RUN_DIR}/grid.csv" "${OUT_DIR}/grid.csv"
printf '{\n  "run": "%s",\n  "Dc": %s,\n  "max_rows": %s,\n  "delta_beta": %s,\n  "side_min_rows": %s,\n  "slurm_job": %s,\n  "started": "%s",\n  "ended": "%s",\n  "exit_code": %s\n}\n' \
  "${RUN}" "${DC}" "${MAX_ROWS}" "${DELTA_BETA}" "${SIDE_MIN_ROWS}" "${SLURM_JOB_ID:-0}" "${STARTED}" "${ENDED}" "${JULIA_STATUS}" > "${OUT_DIR}/job_meta.json"
printf 'PROGRESS stage=finished run=%s Dc=%s ended=%s exit_code=%s\n' "${RUN}" "${DC}" "${ENDED}" "${JULIA_STATUS}"
exit "${JULIA_STATUS}"
