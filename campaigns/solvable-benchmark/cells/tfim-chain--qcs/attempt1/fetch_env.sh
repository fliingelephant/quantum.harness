#!/usr/bin/env bash
set -euo pipefail

CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--qcs"
REMOTE_RESULT="/hpc2hdd/home/hzhou361/quantum.harness/results/tfim-chain--qcs-env"
JOB_TOKEN='$SLURM_JOB_ID'
REMOTE_COMMAND="set -euo pipefail; { mkdir -p '${REMOTE_RESULT}'; cp '${CELL_ROOT}/uv.lock' '${REMOTE_RESULT}/uv.lock'; cp '${CELL_ROOT}/requirements.lock.txt' '${REMOTE_RESULT}/requirements.lock.txt'; cp '${CELL_ROOT}/pyproject.toml' '${REMOTE_RESULT}/pyproject.toml.remote'; sha256sum '${REMOTE_RESULT}/uv.lock' '${REMOTE_RESULT}/requirements.lock.txt' '${REMOTE_RESULT}/pyproject.toml.remote' > '${REMOTE_RESULT}/sha256sums.txt'; printf '%s\\n' '{\"status\":\"ok\",\"cell\":\"tfim-chain--qcs\",\"artifact\":\"isolated-uv-environment\"}' > '${REMOTE_RESULT}/manifest.json'; echo 'PROGRESS environment-artifacts-copied'; } > '${CELL_ROOT}/job-${JOB_TOKEN}.out' 2>&1"
printf -v WRAPPED '%q' "$REMOTE_COMMAND"

REPO="$(cd "$(dirname "$0")/../../../.." && pwd)"
cd "$REPO"
scripts/harness_slurm.sh submit \
  --script "--wrap=${WRAPPED}" \
  --partition debug \
  --time 00:05:00 \
  --cpus 1 \
  --extra "--job-name=tfim-qcs-env --output=/dev/null"
