#!/usr/bin/env bash
# submit_frontier.sh — ship run_frontier.sh and launch the LTRG frontier job on hpc2.
# Reuses the remote cell env/depot and the already-validated tfim_ltrg.jl.
set -euo pipefail
export HARNESS_CLUSTER_PROFILE=hpc2

RUN="${1:?run id}"; L="${2:?L}"; BETA="${3:?beta}"; POINTS="${4:?points}"
PARTITION="${5:-i64m512u}"; WALLTIME="${6:-03:00:00}"; CPUS="${7:-16}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--ltrg"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
PAYLOAD="$(base64 < "${CELL_DIR}/run_frontier.sh" | tr -d '\n')"
REMOTE_COMMAND="mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d > '${CELL_ROOT}/run_frontier.sh'; exec bash '${CELL_ROOT}/run_frontier.sh' '${RUN}' '${L}' '${BETA}' '${POINTS}'"
printf -v WRAPPED '%q' "${REMOTE_COMMAND}"

cd "${REPO}"
bash scripts/harness_slurm.sh submit \
  --script "--wrap=${WRAPPED}" \
  --partition "${PARTITION}" \
  --time "${WALLTIME}" \
  --cpus "${CPUS}" \
  --extra "--job-name=tfim-ltrg-frontier --output=${REMOTE_RESULTS}/slurm-%j.out"
