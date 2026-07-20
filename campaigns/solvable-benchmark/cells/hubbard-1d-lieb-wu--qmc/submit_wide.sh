#!/bin/bash
set -euo pipefail

if [[ "$#" -ne 6 ]]; then
    echo "usage: $0 L role partition HH:MM:SS tasks mode" >&2
    echo "mode: probe | frontier" >&2
    exit 2
fi

L="$1"
ROLE="$2"
PARTITION="$3"
WALLTIME="$4"
TASKS="$5"
MODE="$6"
CELL_SLUG="hubbard-1d-lieb-wu--qmc"
CELL_DIR="campaigns/solvable-benchmark/cells/${CELL_SLUG}"
RUN="${CELL_SLUG}-L${L}-${ROLE}"
RUN_DIR="results/${RUN}"

python3 - "$WALLTIME" "$TASKS" <<'PY'
import sys

hours, minutes, seconds = map(int, sys.argv[1].split(":"))
wall_hours = hours + minutes / 60 + seconds / 3600
tasks = int(sys.argv[2])
if wall_hours > 3:
    raise SystemExit(f"request rejected: {wall_hours:g} h exceeds reset wall cap")
if tasks * wall_hours > 100:
    raise SystemExit(
        f"request rejected: {tasks * wall_hours:g} core-hours exceeds per-run cap"
    )
print(f"REQUEST tasks={tasks} wall_h={wall_hours:.17g} core_h={tasks * wall_hours:.17g}")
PY

mkdir -p "$RUN_DIR/configs"
python3 - "$RUN_DIR" "$RUN" "$L" "$ROLE" "$TASKS" "$MODE" <<'PY'
import itertools
import json
import pathlib
import sys

run_dir, run, size, role, tasks, mode = sys.argv[1:]
run_dir = pathlib.Path(run_dir)
size = int(size)
tasks = int(tasks)
if size % 4 != 2:
    raise SystemExit("frontier sizes must preserve the closed-shell L=4n+2 subsequence")

if mode == "probe":
    variants = [{
        "deltau": 0.05,
        "N_wlk": 20,
        "N_blksteps": 10,
        "N_eqblk": 1,
        "N_blk": 3,
        "itv_modsvd": 5,
        "itv_pc": 10,
        "itv_Em": 10,
    } for _ in range(tasks)]
elif mode == "frontier":
    grid = []
    for dt, eq_blocks in ((0.1, 2), (0.05, 3), (0.025, 5)):
        for walkers in (100, 200, 400):
            grid.append({
                "deltau": dt,
                "N_wlk": walkers,
                "N_blksteps": 160,
                "N_eqblk": eq_blocks,
                "N_blk": 40,
                "itv_modsvd": 5,
                "itv_pc": 10,
                "itv_Em": 10,
            })
    variants = list(itertools.islice(itertools.cycle(grid), tasks))
else:
    raise SystemExit(f"unknown mode: {mode}")

cells = []
for index, variant in enumerate(variants, start=1):
    variant = variant | {"seed": 27072000 + size * 1000 + index}
    cell_id = f"L{size}-chain{index:02d}"
    config = run_dir / "configs" / f"{cell_id}.json"
    config.write_text(json.dumps({
        "L": size,
        "role": role,
        "variants": [variant],
    }, indent=2, sort_keys=True) + "\n")
    cells.append({
        "cell_id": cell_id,
        "params": {"L": size, "config": str(config)},
    })

(run_dir / "run_spec.json").write_text(json.dumps({
    "run_id": run,
    "run_dir": str(run_dir),
    "settings": {
        "method": "CPMC/AFQMC",
        "software": "CPMC-Lab 2.0",
        "parallelism": "one independent CPMC chain per one-core Slurm array task",
    },
    "provenance": {"base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"},
    "cells": cells,
}, indent=2, sort_keys=True) + "\n")
PY

rsync -az "$CELL_DIR/hubbard_cpmc_driver.m" hpc2:/hpc2hdd/home/hzhou361/quantum.harness/scripts/hubbard_1d_lieb_wu_qmc_driver.m
rsync -az "$CELL_DIR/hubbard-1d-lieb-wu--qmc_run.sh" hpc2:/hpc2hdd/home/hzhou361/quantum.harness/scripts/hubbard-1d-lieb-wu--qmc_run.sh
rsync -az "$RUN_DIR/" "hpc2:/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}/"

SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
SUBMIT_OUTPUT="$(scripts/harness_slurm.sh submit \
    --array "$TASKS" \
    --run-spec "$RUN_DIR/run_spec.json" \
    --command 'bash scripts/hubbard-1d-lieb-wu--qmc_run.sh' \
    --partition "$PARTITION" \
    --time "$WALLTIME" \
    --cpus 1 \
    --extra "--output=${RUN_DIR}/slurm-%A_%a.out --job-name=hubbard-qmc-L${L}")"
printf '%s\n' "$SUBMIT_OUTPUT"
JOB_ID="$(printf '%s\n' "$SUBMIT_OUTPUT" | awk '/^job_id:/{print $2}')"
STATUS_OUTPUT="$(scripts/harness_slurm.sh status "$JOB_ID")"
printf '%s\n' "$STATUS_OUTPUT"

python3 - "$CELL_DIR/submission-${JOB_ID}.json" "$JOB_ID" "$L" "$ROLE" "$PARTITION" "$WALLTIME" "$TASKS" "$MODE" "$SUBMITTED" "$STATUS_OUTPUT" <<'PY'
import json
import pathlib
import sys

path, job, size, role, partition, walltime, tasks, mode, submitted, status = sys.argv[1:]
pathlib.Path(path).write_text(json.dumps({
    "job_id": int(job),
    "size": int(size),
    "role": role,
    "partition": partition,
    "walltime": walltime,
    "cpus_per_task": 1,
    "tasks": int(tasks),
    "mode": mode,
    "requested_core_h": int(tasks) * sum(
        part * factor for part, factor in zip(map(int, walltime.split(":")), (1, 1 / 60, 1 / 3600))
    ),
    "submitted": submitted,
    "immediate_status": status,
}, indent=2, sort_keys=True) + "\n")
PY

echo "SUBMITTED_AT $SUBMITTED"
echo "JOB_ID $JOB_ID"
echo "RUN $RUN"
