#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
L="${2:?L required}"
BETA="${3:?beta required}"
TAUS="${4:?comma-separated taus required}"
DCS="${5:?comma-separated Dcs required}"
PARTITION="${6:?partition required}"
WALLTIME="${7:?walltime required}"
CPUS="${8:?cpus required}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--ltrg"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
PAYLOAD="$(tar -czf - -C "${CELL_DIR}" hubbard_ltrg.jl run_ltrg.sh Project.toml | base64 | tr -d '\n')"
REMOTE_COMMAND="mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d | tar -xzf - -C '${CELL_ROOT}'; exec bash '${CELL_ROOT}/run_ltrg.sh' '${RUN}' '${L}' '${BETA}' '${TAUS}' '${DCS}' >${CELL_ROOT}/job-\${SLURM_JOB_ID}.out 2>&1"
printf -v WRAPPED '%q' "${REMOTE_COMMAND}"

cd "${REPO}"
scripts/harness_slurm.sh submit \
  --script "--wrap=${WRAPPED}" \
  --partition "${PARTITION}" \
  --time "${WALLTIME}" \
  --cpus "${CPUS}" \
  --extra "--job-name=hubbard-ltrg-L${L} --output=/dev/null"
