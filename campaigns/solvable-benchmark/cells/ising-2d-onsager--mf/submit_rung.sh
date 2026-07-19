#!/usr/bin/env bash
set -euo pipefail

L="${1:?usage: submit_rung.sh L partition walltime cpus monitor_interval monitor_checks}"
PARTITION="${2:?usage: submit_rung.sh L partition walltime cpus monitor_interval monitor_checks}"
WALLTIME="${3:?usage: submit_rung.sh L partition walltime cpus monitor_interval monitor_checks}"
CPUS="${4:?usage: submit_rung.sh L partition walltime cpus monitor_interval monitor_checks}"
MONITOR_INTERVAL="${5:?usage: submit_rung.sh L partition walltime cpus monitor_interval monitor_checks}"
MONITOR_CHECKS="${6:?usage: submit_rung.sh L partition walltime cpus monitor_interval monitor_checks}"
CELL_DIR="campaigns/solvable-benchmark/cells/ising-2d-onsager--mf"
RUN="ising-2d-onsager--mf-L${L}"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"

python3 "$CELL_DIR/prepare_run.py" "$L"
rsync -az \
    "$CELL_DIR/ising_mf.jl" \
    hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--mf_ising_mf.jl"
rsync -az \
    "$CELL_DIR/ising-2d-onsager--mf_entry.sh" \
    hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--mf_entry.sh"
rsync -az \
    "$CELL_DIR/Project.toml" \
    hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--mf_Project.toml"
rsync -az "results/$RUN/" hpc2:"$REMOTE_REPO/results/$RUN/"

SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
OUT="$(scripts/harness_slurm.sh submit \
    --script scripts/harness_array_sbatch.sh \
    --array 1 \
    --run-spec "results/$RUN/run_spec.json" \
    --command "scripts/ising-2d-onsager--mf_entry.sh" \
    --partition "$PARTITION" \
    --time "$WALLTIME" \
    --cpus "$CPUS" \
    --extra "--job-name=ising-mf-L${L} --output=results/$RUN/slurm-%A_%a.out")"
printf '%s\n' "$OUT"
JOB_ID="$(printf '%s\n' "$OUT" | awk '/^job_id:/{print $2}')"
test -n "$JOB_ID"
scripts/harness_slurm.sh status "$JOB_ID"
python3 "$CELL_DIR/monitor_job.py" "$RUN" "$JOB_ID" \
    --submitted "$SUBMITTED" --interval "$MONITOR_INTERVAL" --max-checks "$MONITOR_CHECKS"
python3 - "$CELL_DIR" "$L" "$JOB_ID" "$PARTITION" "$WALLTIME" "$CPUS" "$SUBMITTED" <<'PY'
import json
import pathlib
import sys

cell_dir, size, job, partition, walltime, cpus, submitted = sys.argv[1:]
payload = {
    "size": int(size),
    "slurm_job": int(job),
    "partition": partition,
    "walltime_request": walltime,
    "cpus": int(cpus),
    "submitted": submitted,
}
path = pathlib.Path(cell_dir) / f"submission-{job}.json"
path.write_text(json.dumps(payload, indent=2) + "\n")
PY
