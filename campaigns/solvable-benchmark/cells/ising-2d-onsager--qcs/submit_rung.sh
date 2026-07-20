#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
SIZE="${2:?linear size required}"
DEPTHS="${3:?comma-separated depths required}"
PARTITION="${4:?partition required}"
WALLTIME="${5:?walltime required}"
CPUS="${6:?cpus required}"
MAXITER="${7:-250}"
WARM_RUN="${8:-}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--qcs"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"

SPEC="$(mktemp)"
trap 'rm -f "$SPEC"' EXIT
python3 - "$SPEC" "$RUN" "$REMOTE_RESULTS" "$SIZE" "$DEPTHS" "$MAXITER" "$WARM_RUN" <<'PY'
import json, pathlib, sys
path, run, run_dir, size, depths, maxiter, warm_run = sys.argv[1:]
params = {
    "L": int(size),
    "T": 2.269185314213022,
    "J": 1.0,
    "depths": [int(value) for value in depths.split(",")],
    "seeds": [11, 29, 47],
    "maxiter": int(maxiter),
    "progress_every": 10,
}
if warm_run:
    params["warm_manifest"] = f"/hpc2hdd/home/hzhou361/quantum.harness/results/{warm_run}/manifest.json"
spec = {
    "run_id": run,
    "run_dir": run_dir,
    "cells": [{"cell_id": f"L{size}", "params": params}],
}
pathlib.Path(path).write_text(json.dumps(spec, indent=2) + "\n")
PY

PAYLOAD="$(tar -czf - -C "$CELL_DIR" pyproject.toml ising_qcs.py ising-2d-onsager--qcs-run.sh | base64 | tr -d '\n')"
SPEC64="$(base64 < "$SPEC" | tr -d '\n')"
REMOTE_COMMAND="mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d | tar -xzf - -C '${CELL_ROOT}'; echo '${SPEC64}' | base64 -d > '${CELL_ROOT}/${RUN}.json'; export QCS_RUN_SPEC='${CELL_ROOT}/${RUN}.json'; exec bash '${CELL_ROOT}/ising-2d-onsager--qcs-run.sh' >'${CELL_ROOT}/job-'\${SLURM_JOB_ID}'.out' 2>&1"
printf -v WRAPPED '%q' "$REMOTE_COMMAND"

cd "$REPO"
scripts/harness_slurm.sh submit \
  --script "--wrap=${WRAPPED}" \
  --partition "$PARTITION" \
  --time "$WALLTIME" \
  --cpus "$CPUS" \
  --extra "--job-name=ising-qcs-L${SIZE} --output=/dev/null"
