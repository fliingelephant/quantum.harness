#!/bin/bash
set -euo pipefail

L="${1:?usage: submit_rung.sh L partition walltime cpus}"
PARTITION="${2:?usage: submit_rung.sh L partition walltime cpus}"
WALLTIME="${3:?usage: submit_rung.sh L partition walltime cpus}"
CPUS="${4:?usage: submit_rung.sh L partition walltime cpus}"
CELL_DIR="campaigns/solvable-benchmark/cells/ising-2d-onsager--ed"
RUN="ising-2d-onsager--ed-L${L}"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"

uv run --project .knowledge/solvable python "$CELL_DIR/prepare_run.py" "$L"
ssh hpc2 "mkdir -p '$REMOTE_REPO/scripts' '$REMOTE_REPO/results/$RUN'"
rsync -az \
    "$CELL_DIR/ising_ed.jl" \
    hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--ed_ising_ed.jl"
rsync -az \
    "$CELL_DIR/ising-2d-onsager--ed_run.sh" \
    hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--ed_run.sh"
rsync -az \
    "$CELL_DIR/Project.toml" \
    hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--ed_Project.toml"
rsync -az "results/$RUN/run_spec.json" hpc2:"$REMOTE_REPO/results/$RUN/run_spec.json"

SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
OUT="$(scripts/harness_slurm.sh submit \
    --script scripts/harness_array_sbatch.sh \
    --array 1 \
    --run-spec "results/$RUN/run_spec.json" \
    --command "scripts/ising-2d-onsager--ed_run.sh" \
    --partition "$PARTITION" \
    --time "$WALLTIME" \
    --cpus "$CPUS" \
    --extra "--job-name=ising-ed-L${L} --output=results/$RUN/slurm-%j.out")"
printf '%s\n' "$OUT"
JOB_ID="$(printf '%s\n' "$OUT" | awk '/^job_id:/{print $2}')"
test -n "$JOB_ID"
scripts/harness_slurm.sh status "$JOB_ID"
if (( L >= 4 )); then
    MONITOR_INTERVAL=30
    MONITOR_CHECKS=360
else
    MONITOR_INTERVAL=2
    MONITOR_CHECKS=60
fi
python3 "$CELL_DIR/monitor_job.py" "$RUN" "$JOB_ID" \
    --submitted "$SUBMITTED" --interval "$MONITOR_INTERVAL" --max-checks "$MONITOR_CHECKS"
python3 - "$CELL_DIR" "$L" "$JOB_ID" "$PARTITION" "$WALLTIME" "$CPUS" "$SUBMITTED" <<'PY'
import json
import pathlib
import sys

cell_dir, size, job, partition, walltime, cpus, submitted = sys.argv[1:]
payload = {
    "size": int(size), "slurm_job": int(job), "partition": partition,
    "walltime_request": walltime, "cpus": int(cpus), "submitted": submitted,
}
path = pathlib.Path(cell_dir) / f"submission-{job}.json"
path.write_text(json.dumps(payload, indent=2) + "\n")
PY
