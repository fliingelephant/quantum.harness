#!/usr/bin/env bash
# Frontier runner with auto-resume: if a checkpoint for this D exists, the run
# continues from it; otherwise it starts fresh. Each Slurm job appends its own
# rung.<jobid>.json + progress.<jobid>.log so chained runs never clobber.
set -euo pipefail

D="${1:?usage: run_frontier.sh D}"
SLUG="hubbard-1d-lieb-wu--mps"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"
OUT_DIR="${REMOTE_REPO}/results/${SLUG}/d${D}-frontier"
CKPT="${CELL_ROOT}/ckpt-d${D}.bin"
JULIA_SOURCE="${REMOTE_REPO}/scripts/${SLUG}-hubbard_mps.jl"
JOB="${SLURM_JOB_ID:-manual}"

mkdir -p "${OUT_DIR}"
LOG="${OUT_DIR}/progress.${JOB}.log"
: > "${LOG}"
exec > >(tee -a "${LOG}") 2>&1
STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'PROGRESS stage=bootstrap D=%s job=%s node=%s started=%s ckpt_present=%s\n' \
  "${D}" "${JOB}" "$(hostname)" "${STARTED}" "$([[ -f ${CKPT} ]] && echo yes || echo no)"

export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
export JULIA_NUM_THREADS=1
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"

INIT_ARGS=()
[[ -f "${CKPT}" ]] && INIT_ARGS=(--init "${CKPT}")

set +e
stdbuf -oL julia --project="${ENV_DIR}" "${JULIA_SOURCE}" \
  --D "${D}" --output "${OUT_DIR}/rung.${JOB}.json" \
  --checkpoint "${CKPT}" ${INIT_ARGS[@]+"${INIT_ARGS[@]}"}
JULIA_STATUS="$?"
set -e

ENDED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf '{\n  "D": %s,\n  "slurm_job": "%s",\n  "node": "%s",\n  "started": "%s",\n  "ended": "%s",\n  "exit_code": %s\n}\n' \
  "${D}" "${JOB}" "$(hostname)" "${STARTED}" "${ENDED}" "${JULIA_STATUS}" > "${OUT_DIR}/job_meta.${JOB}.json"
printf 'PROGRESS stage=finished D=%s ended=%s exit_code=%s\n' "${D}" "${ENDED}" "${JULIA_STATUS}"
exit "${JULIA_STATUS}"
