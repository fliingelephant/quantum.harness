#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
SIZE="${2:?size required}"
REPRESENTATION="${3:?mps or statevector required}"
DEPTHS="${4:?comma-separated depths required}"
CHIS="${5:?comma-separated chis required}"
SEEDS="${6:?comma-separated seeds required}"
PARTITION="${7:?partition required}"
WALLTIME="${8:?walltime required}"
CPUS="${9:?cpus required}"
MAXITER="${10:-180}"
BENCHMARK_ONLY="${11:-false}"
GRADIENT_MODE="${12:-reverse-ad}"
OPTIMIZER="${13:-}"
WARM_RUN="${14:-}"
ANSATZ_BOUNDARY="${15:-periodic}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--qcs"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
SPEC="$(mktemp)"
trap 'rm -f "$SPEC"' EXIT
python3 - "$SPEC" "$RUN" "$REMOTE_RESULTS" "$SIZE" "$REPRESENTATION" "$DEPTHS" "$CHIS" "$SEEDS" "$MAXITER" "$BENCHMARK_ONLY" "$GRADIENT_MODE" "$OPTIMIZER" "$WARM_RUN" "$ANSATZ_BOUNDARY" <<'PY'
import json, pathlib, sys
path, run, run_dir, size, representation, depths, chis, seeds, maxiter, benchmark_only, gradient_mode, optimizer, warm_run, ansatz_boundary = sys.argv[1:]
params = {
    "L": int(size), "J": 1.0, "h": 1.0, "representation": representation,
    "depths": [int(x) for x in depths.split(",")],
    "chis": [int(x) for x in chis.split(",")],
    "seeds": [int(x) for x in seeds.split(",")],
    "maxiter": int(maxiter), "progress_every": 10,
    "benchmark_only": benchmark_only.lower() == "true",
    "gradient_mode": gradient_mode,
    "ansatz_boundary": ansatz_boundary,
}
if optimizer:
    params["optimizer"] = optimizer
if warm_run:
    params["warm_manifest"] = f"/hpc2hdd/home/hzhou361/quantum.harness/results/{warm_run}/manifest.json"
pathlib.Path(path).write_text(json.dumps({"run_id": run, "run_dir": run_dir, "cells": [{"cell_id": f"L{size}", "params": params}]}, indent=2) + "\n")
PY

PAYLOAD="$(tar -czf - -C "$CELL_DIR" pyproject.toml tfim_qcs.py tfim-chain--qcs-run.sh | base64 | tr -d '\n')"
SPEC64="$(base64 < "$SPEC" | tr -d '\n')"
REMOTE_COMMAND="rm -rf '${REMOTE_RESULTS}'; mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d | tar -xzf - -C '${CELL_ROOT}'; echo '${SPEC64}' | base64 -d > '${REMOTE_RESULTS}/run_spec.json'; export QCS_RUN_SPEC='${REMOTE_RESULTS}/run_spec.json'; exec bash '${CELL_ROOT}/tfim-chain--qcs-run.sh' >'${CELL_ROOT}/job-'\${SLURM_JOB_ID}'.out' 2>&1"
printf -v WRAPPED '%q' "$REMOTE_COMMAND"
cd "$REPO"
scripts/harness_slurm.sh submit --script "--wrap=${WRAPPED}" --partition "$PARTITION" --time "$WALLTIME" --cpus "$CPUS" --extra "--job-name=tfim-qcs-L${SIZE} --output=/dev/null"
