#!/usr/bin/env bash
# Ship the AKLT LTRG scripts inline (base64 tar) and submit one single-node job.
# Builds/reuses the cell-private env/depot at CELL_ROOT on hpc2.
set -euo pipefail

RUN="${1:?run id required}"
LS="${2:?Ls required}"
BETAS="${3:?betas required}"
TAUS="${4:?taus required}"
DCS="${5:?Dcs required}"
PARTITION="${6:?partition required}"
WALLTIME="${7:?walltime required}"
CPUS="${8:?cpus required}"
CUTOFF="${9:-1e-12}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--ltrg"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
PAYLOAD="$(tar -czf - -C "${CELL_DIR}" aklt_ltrg.jl run_aklt.sh Project.toml | base64 | tr -d '\n')"
REMOTE_COMMAND="mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d | tar -xzf - -C '${CELL_ROOT}'; exec bash '${CELL_ROOT}/run_aklt.sh' '${RUN}' '${LS}' '${BETAS}' '${TAUS}' '${DCS}' '${CUTOFF}' >${CELL_ROOT}/job-\${SLURM_JOB_ID}.out 2>&1"
printf -v WRAPPED '%q' "${REMOTE_COMMAND}"

cd "${REPO}"
HARNESS_CLUSTER_PROFILE=hpc2 scripts/harness_slurm.sh submit \
  --script "--wrap=${WRAPPED}" \
  --partition "${PARTITION}" \
  --time "${WALLTIME}" \
  --cpus "${CPUS}" \
  --extra "--job-name=aklt-ltrg-${RUN} --output=${REMOTE_RESULTS}/slurm-%j.out"
