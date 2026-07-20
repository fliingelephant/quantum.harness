#!/usr/bin/env bash
# run_plan.sh PLAN.json PARTITION WALLTIME
#
# Wide-array launcher for a QMC frontier/calibration round. Enforces the RESET
# caps (per-chain wall <= 3 h AND tasks x wall <= 100 core-h), generates the
# run_dir from PLAN.json, ships the (unchanged) driver + runner + configs to the
# remote quantum.harness checkout, submits a one-core-per-chain array, and
# records a submission receipt.  Compute lands on hpc2 only, via harness_slurm.sh.
set -euo pipefail

PLAN="${1:?usage: run_plan.sh PLAN.json PARTITION WALLTIME}"
PARTITION="${2:?partition required (i64m512u=64c or a128m512u=128c)}"
WALLTIME="${3:?walltime HH:MM:SS required}"

CELL_SLUG="hubbard-1d-lieb-wu--qmc"
CELL_DIR="campaigns/solvable-benchmark/cells/${CELL_SLUG}"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
export HARNESS_CLUSTER_PROFILE=hpc2

RUN="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["run_id"])' "$PLAN")"
RUN_DIR="results/${RUN}"
TASKS="$(python3 "$CELL_DIR/plan_run.py" "$PLAN")"

# --- cap guard (mirrors submit_wide.sh; rejects the banned narrow-long geometry)
python3 - "$WALLTIME" "$TASKS" <<'PY'
import sys
h, m, s = map(int, sys.argv[1].split(":"))
wall_h = h + m/60 + s/3600
tasks = int(sys.argv[2])
if wall_h > 3:
    raise SystemExit(f"REJECT: wall {wall_h:g} h exceeds 3 h cap")
if tasks * wall_h > 100:
    raise SystemExit(f"REJECT: {tasks*wall_h:g} core-h exceeds 100 core-h cap")
print(f"REQUEST tasks={tasks} wall_h={wall_h:.6g} core_h={tasks*wall_h:.6g}")
PY

# --- ship unchanged driver + runner + this round's configs
rsync -az "$CELL_DIR/hubbard_cpmc_driver.m"           "hpc2:${REMOTE_REPO}/scripts/hubbard_1d_lieb_wu_qmc_driver.m"
rsync -az "$CELL_DIR/hubbard-1d-lieb-wu--qmc_run.sh"   "hpc2:${REMOTE_REPO}/scripts/hubbard-1d-lieb-wu--qmc_run.sh"
rsync -az "$RUN_DIR/"                                  "hpc2:${REMOTE_REPO}/${RUN_DIR}/"

SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
SUBMIT_OUTPUT="$(scripts/harness_slurm.sh submit \
    --array "$TASKS" \
    --run-spec "$RUN_DIR/run_spec.json" \
    --command 'bash scripts/hubbard-1d-lieb-wu--qmc_run.sh' \
    --partition "$PARTITION" \
    --time "$WALLTIME" \
    --cpus 1 \
    --extra "--output=${RUN_DIR}/slurm-%A_%a.out --job-name=hub-qmc-${RUN} -x cpu1-17,cpu1-108")"
printf '%s\n' "$SUBMIT_OUTPUT"
JOB_ID="$(printf '%s\n' "$SUBMIT_OUTPUT" | awk '/^job_id:/{print $2}')"

printf '%s\n' "$SUBMIT_OUTPUT" | python3 - "$CELL_DIR/submission-${JOB_ID}.json" \
    "$JOB_ID" "$RUN" "$PARTITION" "$WALLTIME" "$TASKS" "$SUBMITTED" <<'PY'
import json, pathlib, sys
out, job, run, part, wall, tasks, submitted = sys.argv[1:]
h, m, s = map(int, wall.split(":"))
pathlib.Path(out).write_text(json.dumps({
    "job_id": int(job), "run": run, "partition": part, "walltime": wall,
    "cpus_per_task": 1, "tasks": int(tasks),
    "requested_core_h": int(tasks) * (h + m/60 + s/3600),
    "submitted": submitted,
}, indent=2, sort_keys=True) + "\n")
PY

echo "JOB_ID ${JOB_ID}"
echo "RUN ${RUN}"
