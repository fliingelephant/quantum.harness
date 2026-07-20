#!/usr/bin/env bash
# Ship the frontier scripts inline (base64 tar) and submit one single-node job.
# Reuses the pre-built env/depot at CELL_ROOT on hpc2.
set -euo pipefail

RUN="${1:?run id required}"
LS="${2:?Ls required}"
BETAS="${3:?betas required}"
TAUS="${4:?taus required}"
DCS="${5:?Dcs required}"
U="${6:?U required}"
PARTITION="${7:?partition required}"
WALLTIME="${8:?walltime required}"
CPUS="${9:?cpus required}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--ltrg"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
PAYLOAD="$(tar -czf - -C "${CELL_DIR}" hubbard_ltrg_frontier.jl run_frontier.sh Project.toml | base64 | tr -d '\n')"
REMOTE_COMMAND="mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d | tar -xzf - -C '${CELL_ROOT}'; exec bash '${CELL_ROOT}/run_frontier.sh' '${RUN}' '${LS}' '${BETAS}' '${TAUS}' '${DCS}' '${U}' >${CELL_ROOT}/job-\${SLURM_JOB_ID}.out 2>&1"
printf -v WRAPPED '%q' "${REMOTE_COMMAND}"

cd "${REPO}"
HARNESS_CLUSTER_PROFILE=hpc2 scripts/harness_slurm.sh submit \
  --script "--wrap=${WRAPPED}" \
  --partition "${PARTITION}" \
  --time "${WALLTIME}" \
  --cpus "${CPUS}" \
  --extra "--job-name=hubfront-${RUN} --output=/dev/null"
