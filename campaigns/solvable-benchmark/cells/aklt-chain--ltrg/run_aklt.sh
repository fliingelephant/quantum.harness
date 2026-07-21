#!/usr/bin/env bash
# Remote runner: build/reuse the cell-private ITensors env/depot at CELL_ROOT,
# cool once to beta_max, checkpoint-measure u(beta), <S^z S^z>, f(beta) at every
# L. Args from the submit wrapper.
set -euo pipefail

RUN="${1:?run id required}"
LS="${2:?Ls (comma-separated) required}"
BETAS="${3:?beta checkpoints (comma-separated) required}"
TAUS="${4:?taus (comma-separated) required}"
DCS="${5:?Dcs (comma-separated) required}"
CUTOFF="${6:-1e-12}"

SLUG="aklt-chain--ltrg"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"
RUN_DIR="${CELL_ROOT}/runs/${RUN}"
OUT_DIR="${REMOTE_REPO}/results/${RUN}"

export JULIAUP_SKIP_SELF_UPDATE=1   # hpc2 gotcha: juliaup self-update hangs on login node

mkdir -p "${ENV_DIR}" "${RUN_DIR}" "${OUT_DIR}/environment"
: > "${RUN_DIR}/progress.log"
exec > >(tee -a "${RUN_DIR}/progress.log" "${OUT_DIR}/progress.log") 2>&1
STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'PROGRESS stage=bootstrap run=%s Ls=%s betas=%s taus=%s dcs=%s cutoff=%s started=%s\n' \
  "${RUN}" "${LS}" "${BETAS}" "${TAUS}" "${DCS}" "${CUTOFF}" "${STARTED}"

cp "${CELL_ROOT}/Project.toml" "${ENV_DIR}/Project.toml"
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
printf 'PROGRESS stage=env-instantiate project=%s\n' "${ENV_DIR}"
julia --project="${ENV_DIR}" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
julia --project="${ENV_DIR}" -e 'using ITensors; println("ENV_READY ITensors=", pkgversion(ITensors)); flush(stdout)'

export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
printf 'PROGRESS stage=threads cpus=%s\n' "${SLURM_CPUS_PER_TASK:-1}"

set +e
stdbuf -oL julia --project="${ENV_DIR}" "${CELL_ROOT}/aklt_ltrg.jl" \
  --Ls "${LS}" \
  --betas "${BETAS}" \
  --taus "${TAUS}" \
  --dcs "${DCS}" \
  --cutoff "${CUTOFF}" \
  --output "${RUN_DIR}/rung.json" \
  --grid "${RUN_DIR}/grid.csv"
JULIA_STATUS="$?"
set -e

ENDED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
cp "${ENV_DIR}/Project.toml" "${OUT_DIR}/environment/Project.toml" 2>/dev/null || true
cp "${ENV_DIR}/Manifest.toml" "${OUT_DIR}/environment/Manifest.toml" 2>/dev/null || true
[[ -f "${RUN_DIR}/rung.json" ]] && cp "${RUN_DIR}/rung.json" "${OUT_DIR}/rung.json"
[[ -f "${RUN_DIR}/grid.csv" ]] && cp "${RUN_DIR}/grid.csv" "${OUT_DIR}/grid.csv"
printf '{\n  "run": "%s",\n  "Ls": "%s",\n  "betas": "%s",\n  "taus": "%s",\n  "Dcs": "%s",\n  "cutoff": "%s",\n  "slurm_job": %s,\n  "started": "%s",\n  "ended": "%s",\n  "exit_code": %s\n}\n' \
  "${RUN}" "${LS}" "${BETAS}" "${TAUS}" "${DCS}" "${CUTOFF}" "${SLURM_JOB_ID:-0}" "${STARTED}" "${ENDED}" "${JULIA_STATUS}" > "${OUT_DIR}/job_meta.json"
printf 'PROGRESS stage=finished run=%s ended=%s exit_code=%s\n' "${RUN}" "${ENDED}" "${JULIA_STATUS}"
exit "${JULIA_STATUS}"
