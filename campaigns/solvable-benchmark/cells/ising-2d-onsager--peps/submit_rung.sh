#!/bin/bash
set -euo pipefail

CHI_ENV="${1:?usage: submit_rung.sh CHI_ENV PARTITION WALLTIME CPUS [LABEL]}"
PARTITION="${2:?usage: submit_rung.sh CHI_ENV PARTITION WALLTIME CPUS [LABEL]}"
WALLTIME="${3:?usage: submit_rung.sh CHI_ENV PARTITION WALLTIME CPUS [LABEL]}"
CPUS="${4:?usage: submit_rung.sh CHI_ENV PARTITION WALLTIME CPUS [LABEL]}"
LABEL="${5:-redo}"
CELL_DIR="campaigns/solvable-benchmark/cells/ising-2d-onsager--peps"
RUN="ising-2d-onsager--peps-${LABEL}-chi${CHI_ENV}"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"

uv run --project .knowledge/solvable python "$CELL_DIR/prepare_run.py" "$CHI_ENV" --label "$LABEL"
ssh hpc2 "mkdir -p '$REMOTE_REPO/scripts' '$REMOTE_REPO/results/$RUN'"
rsync -az "$CELL_DIR/peps_ising.jl" hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--peps_peps_ising.jl"
rsync -az "$CELL_DIR/run_peps.sh" hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--peps_run_peps.sh"
rsync -az "$CELL_DIR/Project.toml" hpc2:"$REMOTE_REPO/scripts/ising-2d-onsager--peps_Project.toml"
rsync -az "results/$RUN/run_spec.json" hpc2:"$REMOTE_REPO/results/$RUN/run_spec.json"

SUBMITTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
OUT="$(scripts/harness_slurm.sh submit \
    --script scripts/harness_array_sbatch.sh \
    --array 1 \
    --run-spec "results/$RUN/run_spec.json" \
    --command "scripts/ising-2d-onsager--peps_run_peps.sh" \
    --partition "$PARTITION" \
    --time "$WALLTIME" \
    --cpus "$CPUS" \
    --extra "--job-name=ising-peps-${LABEL}-c${CHI_ENV} --output=results/$RUN/slurm-%j.out")"
printf '%s\n' "$OUT"
JOB_ID="$(printf '%s\n' "$OUT" | awk '/^job_id:/{print $2}')"
test -n "$JOB_ID"
scripts/harness_slurm.sh status "$JOB_ID"

python3 - "$CELL_DIR" "$CHI_ENV" "$JOB_ID" "$PARTITION" "$WALLTIME" "$CPUS" "$SUBMITTED" "$RUN" "$LABEL" <<'PY'
import json
import pathlib
import sys

cell_dir, chi, job, partition, walltime, cpus, submitted, run_id, label = sys.argv[1:]
payload = {
    "size": int(chi), "slurm_job": int(job), "partition": partition,
    "walltime_request": walltime, "cpus": int(cpus), "submitted": submitted,
    "run_id": run_id, "attempt": label,
}
(pathlib.Path(cell_dir) / f"submission-{job}.json").write_text(json.dumps(payload, indent=2) + "\n")
PY

if (( CHI_ENV <= 40 )); then
    MONITOR_INTERVAL=120
elif (( CHI_ENV <= 80 )); then
    MONITOR_INTERVAL=600
elif (( CHI_ENV <= 160 )); then
    MONITOR_INTERVAL=900
else
    MONITOR_INTERVAL=600
fi
python3 "$CELL_DIR/monitor_job.py" "$RUN" "$JOB_ID" \
    --submitted "$SUBMITTED" --interval "$MONITOR_INTERVAL" --max-checks 120

uv run --with matplotlib python scripts/parameter_scan.py collect \
    --run-spec "results/$RUN/run_spec.json" \
    --success-field status --success-value ok
