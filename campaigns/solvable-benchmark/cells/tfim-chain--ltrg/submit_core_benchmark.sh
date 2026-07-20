#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
PARTITION="${2:-i64m512u}"
WALLTIME="${3:-00:15:00}"
CPUS="${4:-64}"
THREADS_CSV="${5:-1,2,4,8,16,32,64}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--ltrg"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
PAYLOAD="$(tar -czf - -C "${CELL_DIR}" tfim_ltrg.jl benchmark_cores.sh | base64 | tr -d '\n')"
REMOTE_COMMAND="mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d | tar -xzf - -C '${CELL_ROOT}'; exec bash '${CELL_ROOT}/benchmark_cores.sh' '${RUN}' '${THREADS_CSV}'"
printf -v WRAPPED '%q' "${REMOTE_COMMAND}"

cd "${REPO}"
scripts/harness_slurm.sh submit \
  --script "--wrap=${WRAPPED}" \
  --partition "${PARTITION}" \
  --time "${WALLTIME}" \
  --cpus "${CPUS}" \
  --extra "--job-name=tfim-ltrg-cores --output=${REMOTE_RESULTS}/slurm-%j.out"
