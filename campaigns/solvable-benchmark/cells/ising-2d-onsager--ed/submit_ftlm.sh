#!/bin/bash
set -euo pipefail

L="${1:?usage: submit_ftlm.sh L partition walltime cpus [R] [M_L]}"
PARTITION="${2:?usage: submit_ftlm.sh L partition walltime cpus [R] [M_L]}"
WALLTIME="${3:?usage: submit_ftlm.sh L partition walltime cpus [R] [M_L]}"
CPUS="${4:?usage: submit_ftlm.sh L partition walltime cpus [R] [M_L]}"
R="${5:-20}"
M_L="${6:-50}"
ESTIMATOR="${7:-ftlm}"
CELL_DIR="campaigns/solvable-benchmark/cells/ising-2d-onsager--ed"
RUN="ising-2d-onsager--ed-${ESTIMATOR}-L${L}"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"

.knowledge/solvable/.venv/bin/python "$CELL_DIR/prepare_ftlm.py" "$L" \
    --random-vectors "$R" --lanczos-depth "$M_L" --estimator "$ESTIMATOR"
ssh hpc2 "mkdir -p '$REMOTE_REPO/scripts' '$REMOTE_REPO/results/$RUN'"
rsync -az "$CELL_DIR/ising_ftlm.py" hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--ed_ising_ftlm.py"
rsync -az "$CELL_DIR/ising-2d-onsager--ed_ftlm_run.sh" hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--ed_ftlm_run.sh"
rsync -az "$CELL_DIR/pyproject.toml" hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--ed_pyproject.toml"
rsync -az "results/$RUN/run_spec.json" hpc2:"$REMOTE_REPO/results/$RUN/run_spec.json"

SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
OUT="$(scripts/harness_slurm.sh submit \
    --script scripts/harness_array_sbatch.sh \
    --array 1 \
    --run-spec "results/$RUN/run_spec.json" \
    --command "scripts/ising-2d-onsager--ed_ftlm_run.sh" \
    --partition "$PARTITION" \
    --time "$WALLTIME" \
    --cpus "$CPUS" \
    --extra "--job-name=ising-${ESTIMATOR}-L${L} --output=results/$RUN/slurm-%j.out")"
printf '%s\n' "$OUT"
JOB_ID="$(printf '%s\n' "$OUT" | awk '/^job_id:/{print $2}')"
test -n "$JOB_ID"
scripts/harness_slurm.sh status "$JOB_ID"
if (( L >= 5 )); then
    MONITOR_INTERVAL=180
    MONITOR_CHECKS=50
else
    MONITOR_INTERVAL=10
    MONITOR_CHECKS=180
fi
python3 "$CELL_DIR/monitor_job.py" "$RUN" "$JOB_ID" \
    --submitted "$SUBMITTED" --interval "$MONITOR_INTERVAL" --max-checks "$MONITOR_CHECKS"
python3 - "$CELL_DIR" "$L" "$JOB_ID" "$PARTITION" "$WALLTIME" "$CPUS" "$SUBMITTED" "$R" "$M_L" "$ESTIMATOR" <<'PY'
import json
import pathlib
import sys

cell_dir, size, job, partition, walltime, cpus, submitted, random_vectors, lanczos_depth, estimator = sys.argv[1:]
payload = {
    "size": int(size), "slurm_job": int(job), "partition": partition,
    "walltime_request": walltime, "cpus": int(cpus), "submitted": submitted,
    "random_vectors": int(random_vectors), "lanczos_depth": int(lanczos_depth),
    "estimator": estimator,
}
path = pathlib.Path(cell_dir) / f"submission-{job}.json"
path.write_text(json.dumps(payload, indent=2) + "\n")
PY
