#!/bin/bash
set -euo pipefail

if [[ $# -ne 5 ]]; then
    echo "usage: $0 RUN PARTITION CPUS WALLTIME JOB_NAME" >&2
    exit 2
fi

RUN="$1"
PARTITION="$2"
CPUS="$3"
WALLTIME="$4"
JOB_NAME="$5"

scripts/harness_slurm.sh submit \
    --array 1 \
    --run-spec "results/${RUN}/run_spec.json" \
    --command 'bash scripts/tfim-chain--ed_run.sh' \
    --partition "$PARTITION" \
    --time "$WALLTIME" \
    --cpus "$CPUS" \
    --extra "--output=results/${RUN}/slurm-%A_%a.out --job-name=${JOB_NAME}"
