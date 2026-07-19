#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
DC="${2:?Dc required}"
MAX_ROWS="${3:?max rows required}"
PARTITION="${4:?partition required}"
WALLTIME="${5:?walltime required}"
CPUS="${6:?cpus required}"
INTERVAL="${7:?monitor interval seconds required}"
MAX_CHECKS="${8:?monitor max checks required}"
DELTA_BETA="${9:-5e-4}"
SIDE_MIN_ROWS="${10:-32}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--ltrg"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
PAYLOAD="$(tar -czf - -C "${CELL_DIR}" ising_ltrg.jl run_ltrg.sh Project.toml | base64 | tr -d '\n')"
REMOTE_COMMAND="mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d | tar -xzf - -C '${CELL_ROOT}'; exec bash '${CELL_ROOT}/run_ltrg.sh' '${RUN}' '${DC}' '${MAX_ROWS}' '${DELTA_BETA}' '${SIDE_MIN_ROWS}' >${CELL_ROOT}/job-\${SLURM_JOB_ID}.out 2>&1"
printf -v WRAPPED '%q' "${REMOTE_COMMAND}"

cd "${REPO}"
SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
OUT="$(scripts/harness_slurm.sh submit \
  --script "--wrap=${WRAPPED}" \
  --partition "${PARTITION}" \
  --time "${WALLTIME}" \
  --cpus "${CPUS}" \
  --extra "--job-name=ising-ltrg-Dc${DC} --output=/dev/null")"
printf '%s\n' "${OUT}"
JOB_ID="$(printf '%s\n' "${OUT}" | awk '/^job_id:/{print $2}')"
test -n "${JOB_ID}"
STATUS_OUT="$(scripts/harness_slurm.sh status "${JOB_ID}")"
printf '%s\n' "${STATUS_OUT}"
INITIAL_STATE="$(printf '%s\n' "${STATUS_OUT}" | awk -F: '/^state:/{sub(/^[[:space:]]+/, "", $2); print $2}')"
INITIAL_REASON="$(printf '%s\n' "${STATUS_OUT}" | awk -F: '/^reason:/{sub(/^[[:space:]]+/, "", $2); print $2}')"

python3 - "${CELL_DIR}" "${RUN}" "${DC}" "${MAX_ROWS}" "${JOB_ID}" "${PARTITION}" "${WALLTIME}" "${CPUS}" "${SUBMITTED}" "${DELTA_BETA}" "${SIDE_MIN_ROWS}" "${INITIAL_STATE}" "${INITIAL_REASON}" <<'PY'
import json
import pathlib
import sys

cell_dir, run, dc, max_rows, job, partition, walltime, cpus, submitted, delta_beta, side_min_rows, initial_state, initial_reason = sys.argv[1:]
record = {
    "run_id": run,
    "size": int(dc),
    "max_rows": int(max_rows),
    "slurm_job": int(job),
    "partition": partition,
    "walltime_request": walltime,
    "cpus": int(cpus),
    "submitted": submitted,
    "delta_beta": float(delta_beta),
    "side_min_rows": int(side_min_rows),
    "initial_state": initial_state,
    "initial_pending_reason": initial_reason if initial_state == "PENDING" else None,
}
path = pathlib.Path(cell_dir) / "run-records.json"
records = json.loads(path.read_text()) if path.exists() else []
records.append(record)
path.write_text(json.dumps(records, indent=2) + "\n")
PY

python3 "${CELL_DIR}/monitor_job.py" "${RUN}" "${JOB_ID}" \
  --submitted "${SUBMITTED}" --initial-state "${INITIAL_STATE}" --initial-reason "${INITIAL_REASON}" \
  --interval "${INTERVAL}" --max-checks "${MAX_CHECKS}"
