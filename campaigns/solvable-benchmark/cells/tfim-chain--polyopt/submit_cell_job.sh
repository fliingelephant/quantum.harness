#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
SIZE="${2:?size required}"
ORDER="${3:?order required}"
PARTITION="${4:?partition required}"
WALLTIME="${5:?walltime required}"
CPUS="${6:?cpus required}"
REFINEMENTS="${7:-2}"
ROUTE="${8:-sparse}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
if [[ "${WALLTIME}" == "48:00:00" ]]; then
    WALLTIME="100:00:00"
    printf '%s event=r2-walltime-cap request=100:00:00\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"${CELL_DIR}/run.log"
fi
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--polyopt"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
PAYLOAD="$(tar -czf - -C "${CELL_DIR}" Project.toml tfim_polyopt.jl tfim_polyopt_translation.jl tfim-chain--polyopt-run.sh | base64 | tr -d '\n')"
REMOTE_COMMAND="mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d | tar -xzf - -C '${CELL_ROOT}'; export TFIM_RUN='${RUN}' TFIM_L='${SIZE}' TFIM_ORDER='${ORDER}' TFIM_REFINEMENTS='${REFINEMENTS}' TFIM_ROUTE='${ROUTE}' TFIM_J='1.0' TFIM_H='1.0'; exec bash '${CELL_ROOT}/tfim-chain--polyopt-run.sh' >\"${CELL_ROOT}/job-\${SLURM_JOB_ID}.out\" 2>&1"
printf -v WRAPPED '%q' "${REMOTE_COMMAND}"

cd "${REPO}"
scripts/harness_slurm.sh submit \
    --script "--wrap=${WRAPPED}" \
    --partition "${PARTITION}" \
    --time "${WALLTIME}" \
    --cpus "${CPUS}" \
    --extra "--job-name=tfim-polyopt-L${SIZE}-d${ORDER} --output=/dev/null"
