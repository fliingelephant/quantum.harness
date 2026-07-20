#!/bin/bash
set -euo pipefail

if [[ "$#" -ne 5 ]]; then
    echo "usage: $0 L role partition HH:MM:SS cpus" >&2
    exit 2
fi

L="$1"
ROLE="$2"
PARTITION="$3"
WALLTIME="$4"
CPUS="$5"
CELL_SLUG="hubbard-1d-lieb-wu--qmc"
CELL_DIR="campaigns/solvable-benchmark/cells/${CELL_SLUG}"
RUN="${CELL_SLUG}-L${L}-${ROLE}"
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
python3 - "$RUN_DIR/config.json" "$L" "$ROLE" <<'PY'
import json
import pathlib
import sys

path, size, role = pathlib.Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
if role == "smoke":
    grid = [(0.01, 100, 40, 2, 20, 5, 10, 20)]
else:
    grid = []
    if role in ("refine-320", "production-320"):
        block_steps = 320
        eq_grid = ((0.1, 1), (0.05, 2), (0.025, 3))
    elif role in ("refine", "production-longblocks"):
        block_steps = 160
        eq_grid = ((0.1, 2), (0.05, 3), (0.025, 5))
    else:
        block_steps = 80
        eq_grid = ((0.1, 3), (0.05, 5), (0.025, 10))
    for dt, eq in eq_grid:
        for walkers in (100, 200, 400):
            grid.append((dt, walkers, block_steps, eq, 40, 5, 10, 10))
variants = []
for i, values in enumerate(grid):
    dt, walkers, block_steps, eq_blocks, blocks, modsvd, pc, em = values
    variants.append({
        "deltau": dt,
        "N_wlk": walkers,
        "N_blksteps": block_steps,
        "N_eqblk": eq_blocks,
        "N_blk": blocks,
        "itv_modsvd": modsvd,
        "itv_pc": pc,
        "itv_Em": em,
        "seed": 26072000 + size * 100 + i + (20000 if role in ("refine-320", "production-320") else 10000 if role in ("refine", "production-longblocks") else 0),
    })
payload = {"L": size, "role": role, "variants": variants}
path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY

python3 - "$RUN_DIR/run_spec.json" "$RUN" "$L" <<'PY'
import json
import pathlib
import sys

path, run, size = pathlib.Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
payload = {
    "run_id": run,
    "run_dir": f"results/{run}",
    "settings": {"method": "CPMC/AFQMC", "software": "CPMC-Lab 2.0"},
    "provenance": {"base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"},
    "cells": [{
        "cell_id": f"L{size}",
        "params": {"L": size, "config": f"results/{run}/config.json"},
    }],
}
path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY

rsync -az "$CELL_DIR/hubbard_cpmc_driver.m" hpc2:/hpc2hdd/home/hzhou361/quantum.harness/scripts/hubbard_1d_lieb_wu_qmc_driver.m
rsync -az "$CELL_DIR/hubbard-1d-lieb-wu--qmc_run.sh" hpc2:/hpc2hdd/home/hzhou361/quantum.harness/scripts/hubbard-1d-lieb-wu--qmc_run.sh
rsync -az "$RUN_DIR/" "hpc2:/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}/"

SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
SUBMIT_OUTPUT="$(scripts/harness_slurm.sh submit \
    --array 1 \
    --run-spec "$RUN_DIR/run_spec.json" \
    --command 'bash scripts/hubbard-1d-lieb-wu--qmc_run.sh' \
    --partition "$PARTITION" \
    --time "$WALLTIME" \
    --cpus "$CPUS" \
    --extra "--output=${RUN_DIR}/slurm-%A_%a.out --job-name=hubbard-qmc-L${L}")"
printf '%s\n' "$SUBMIT_OUTPUT"
JOB_ID="$(printf '%s\n' "$SUBMIT_OUTPUT" | awk '/^job_id:/{print $2}')"
STATUS_OUTPUT="$(scripts/harness_slurm.sh status "$JOB_ID")"
printf '%s\n' "$STATUS_OUTPUT"

python3 - "$CELL_DIR/submission-${JOB_ID}.json" "$JOB_ID" "$L" "$ROLE" "$PARTITION" "$WALLTIME" "$CPUS" "$SUBMITTED" "$STATUS_OUTPUT" <<'PY'
import json
import pathlib
import sys

path, job, size, role, partition, walltime, cpus, submitted, status = sys.argv[1:]
payload = {
    "job_id": int(job),
    "size": int(size),
    "role": role,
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
