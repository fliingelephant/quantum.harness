#!/usr/bin/env bash
# Submit one Hubbard-QCS VQE job (may chain several L in one job via LS,
# with cross-L warm transfer of the translation-invariant angles).
set -euo pipefail

RUN="${1:?run id required}"
LS="${2:?comma-separated L list required}"
DEPTHS="${3:?comma-separated depths required}"
SEEDS="${4:?comma-separated seeds required}"
PARTITION="${5:?partition required}"
WALLTIME="${6:?walltime required}"
CPUS="${7:?cpus required}"
MAXITER="${8:-300}"
ANCHORS_FILE="${9:-}"        # optional JSON: {"6": [{"angles": [[...]], "e": -0.6}]}
WARM_FILE="${10:-}"          # optional JSON: {"8": [[he,ho,uu], ...depth rows]}
EXTRA_SBATCH="${11:-}"       # optional extra sbatch flags (e.g. --mem=480G)

export HARNESS_CLUSTER_PROFILE=hpc2
CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "${CELL_DIR}/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--qcs"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
SPEC="$(mktemp)"
trap 'rm -f "$SPEC"' EXIT

python3 - "$SPEC" "$RUN" "$REMOTE_RESULTS" "$LS" "$DEPTHS" "$SEEDS" "$MAXITER" "$ANCHORS_FILE" "$WARM_FILE" <<'PY'
import json, pathlib, sys
path, run, run_dir, ls, depths, seeds, maxiter, anchors_file, warm_file = sys.argv[1:]
# exact finite-L half-filling per-site energies (spin-resolved sector ED, JW signs
# matching the oracle; verified vs oracle dense ED at L=6,8). Bonus finite-size
# cross-check; the primary campaign comparison is the thermodynamic oracle.
e0_finite = {"4": -0.5256871208655202, "6": -0.6114510298121582,
             "8": -0.5754407874986507, "10": -0.5834322635772533,
             "12": -0.5766961302015492, "14": -0.5777392217}
params = {
    "Ls": [int(x) for x in ls.split(",")],
    "t": 1.0, "U": 4.0,
    "depths": [int(x) for x in depths.split(",")],
    "seeds": [int(x) for x in seeds.split(",")],
    "maxiter": 300, "progress_every": 10,
    "tc_check_max_L": 6,
    "e0_thermo": -0.5737293678984545,
    "e0_finite": e0_finite,
}
if maxiter.strip().startswith("{"):
    mj = json.loads(maxiter)
    if "maxiter_by_L" in mj or "opt_budget_s_by_L" in mj:
        params.update(mj)
    else:
        params["maxiter_by_L"] = mj
else:
    params["maxiter"] = int(maxiter)
if anchors_file:
    params["anchor_angles"] = json.loads(pathlib.Path(anchors_file).read_text())
if warm_file:
    params["warm_angles"] = json.loads(pathlib.Path(warm_file).read_text())
pathlib.Path(path).write_text(json.dumps(
    {"run_id": run, "run_dir": run_dir,
     "cells": [{"cell_id": run, "params": params}]}, indent=2) + "\n")
PY

PAYLOAD="$(tar -czf - -C "$CELL_DIR" pyproject.toml hubbard_qcs.py hubbard-1d-lieb-wu--qcs-run.sh | base64 | tr -d '\n')"
SPEC64="$(base64 < "$SPEC" | tr -d '\n')"
REMOTE_COMMAND="rm -rf '${REMOTE_RESULTS}'; mkdir -p '${CELL_ROOT}' '${REMOTE_RESULTS}'; echo '${PAYLOAD}' | base64 -d | tar -xzf - -C '${CELL_ROOT}'; echo '${SPEC64}' | base64 -d > '${REMOTE_RESULTS}/run_spec.json'; export QCS_RUN_SPEC='${REMOTE_RESULTS}/run_spec.json'; exec bash '${CELL_ROOT}/hubbard-1d-lieb-wu--qcs-run.sh' >'${CELL_ROOT}/job-'\${SLURM_JOB_ID}'.out' 2>&1"
printf -v WRAPPED '%q' "$REMOTE_COMMAND"
cd "$REPO"
scripts/harness_slurm.sh submit --script "--wrap=${WRAPPED}" --partition "$PARTITION" --time "$WALLTIME" --cpus "$CPUS" --extra "--job-name=hub-qcs-${RUN} --output=/dev/null ${EXTRA_SBATCH}"
