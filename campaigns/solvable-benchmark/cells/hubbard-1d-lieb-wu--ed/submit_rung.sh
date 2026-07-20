#!/bin/bash
set -euo pipefail

if [[ "$#" -ne 8 ]]; then
    echo "usage: $0 run-suffix mode L momentum parity partition HH:MM:SS cpus" >&2
    exit 2
fi

SUFFIX="$1"
MODE="$2"
L="$3"
MOMENTUM="$4"
PARITY="$5"
PARTITION="$6"
WALLTIME="$7"
CPUS="${8:-}"
if [[ -z "$CPUS" ]]; then
    echo "missing cpus" >&2
    exit 2
fi
CELL_SLUG="hubbard-1d-lieb-wu--ed"
RUN="${CELL_SLUG}-${SUFFIX}"
CELL_DIR="campaigns/solvable-benchmark/cells/${CELL_SLUG}"
RUN_DIR="results/${RUN}"

python3 - "$WALLTIME" "$CPUS" <<'PY'
import sys

hours, minutes, seconds = map(int, sys.argv[1].split(":"))
core_hours = int(sys.argv[2]) * (hours * 3600 + minutes * 60 + seconds) / 3600
if core_hours > 100:
    raise SystemExit(f"request rejected: {core_hours:g} core-hours exceeds R2")
print(f"REQUEST core_h={core_hours:.17g}")
PY

mkdir -p "$RUN_DIR"
python3 - "$RUN_DIR/run_spec.json" "$RUN" "$MODE" "$L" "$MOMENTUM" "$PARITY" <<'PY'
import json
import pathlib
import sys

path, run, mode, size, momentum, parity = sys.argv[1:]
payload = {
    "run": run,
    "cells": [{
        "cell_id": mode if mode in ("validate", "scale") else f"L{size}",
        "params": {
            "mode": mode,
            "L": int(size) if size else None,
            "momentum": int(momentum) if momentum else None,
            "parity": int(parity) if parity else None,
        },
    }],
}
pathlib.Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY

rsync -az "$CELL_DIR/hubbard_ed_symmetry.jl" hpc2:/hpc2hdd/home/hzhou361/quantum.harness/scripts/hubbard-1d-lieb-wu--ed_hubbard_ed_symmetry.jl
rsync -az "$CELL_DIR/hubbard-1d-lieb-wu--ed_run.sh" hpc2:/hpc2hdd/home/hzhou361/quantum.harness/scripts/hubbard-1d-lieb-wu--ed_run.sh
rsync -az "$CELL_DIR/Project.toml" hpc2:/hpc2hdd/home/hzhou361/quantum.harness/scripts/hubbard-1d-lieb-wu--ed_Project.toml
rsync -az "$RUN_DIR" hpc2:/hpc2hdd/home/hzhou361/quantum.harness/results/

SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
SUBMIT_OUTPUT="$(scripts/harness_slurm.sh submit \
    --array 1 \
    --run-spec "$RUN_DIR/run_spec.json" \
    --command 'bash scripts/hubbard-1d-lieb-wu--ed_run.sh' \
    --partition "$PARTITION" \
    --time "$WALLTIME" \
    --cpus "$CPUS" \
    --extra "--output=${RUN_DIR}/slurm-%A_%a.out --job-name=hubbard-ed-${SUFFIX}")"
printf '%s\n' "$SUBMIT_OUTPUT"
JOB_ID="$(printf '%s\n' "$SUBMIT_OUTPUT" | awk '/^job_id:/{print $2}')"
STATUS_OUTPUT="$(scripts/harness_slurm.sh status "$JOB_ID")"
printf '%s\n' "$STATUS_OUTPUT"

python3 - "$CELL_DIR/submission-${JOB_ID}.json" "$JOB_ID" "$SUFFIX" "$MODE" "$L" "$MOMENTUM" "$PARITY" "$PARTITION" "$WALLTIME" "$CPUS" "$SUBMITTED" "$STATUS_OUTPUT" <<'PY'
import json
import pathlib
import sys

path, job, suffix, mode, size, momentum, parity, partition, walltime, cpus, submitted, status = sys.argv[1:]
payload = {
    "job_id": int(job),
    "suffix": suffix,
    "mode": mode,
    "size": int(size) if size else None,
    "momentum": int(momentum) if momentum else None,
    "parity": int(parity) if parity else None,
    "partition": partition,
    "walltime": walltime,
    "cpus": int(cpus),
    "submitted": submitted,
    "immediate_status": status,
}
pathlib.Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY

echo "SUBMITTED_AT $SUBMITTED"
echo "JOB_ID $JOB_ID"
echo "RUN $RUN"
