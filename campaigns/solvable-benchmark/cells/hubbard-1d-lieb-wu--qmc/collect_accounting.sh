#!/bin/bash
set -euo pipefail

JOB_IDS_FILE="scripts/hubbard_1d_lieb_wu_qmc_jobids.txt"
OUTPUT_DIR="results/hubbard-1d-lieb-wu--qmc-accounting"
mkdir -p "$OUTPUT_DIR"
JOB_IDS="$(paste -sd, "$JOB_IDS_FILE")"
SACCT_BIN="$(command -v sacct)"
FORMAT="JobIDRaw,JobID,State,ExitCode,Partition,AllocCPUS,Submit,Start,End,ElapsedRaw,CPUTimeRaw,MaxRSS"
echo "PROGRESS stage=accounting_start job_ids=${JOB_IDS}"
"$SACCT_BIN" -j "$JOB_IDS" --format="$FORMAT" -n -P > "$OUTPUT_DIR/accounting.tsv"

python3 - "$OUTPUT_DIR/accounting.tsv" "$OUTPUT_DIR/accounting.json" "$JOB_IDS_FILE" <<'PY'
import csv
import json
import pathlib
import sys

tsv_path, json_path, ids_path = map(pathlib.Path, sys.argv[1:])
job_ids = [line.strip() for line in ids_path.read_text().splitlines() if line.strip()]
with tsv_path.open() as handle:
    rows = list(csv.DictReader(handle, delimiter="|", fieldnames=[
        "JobIDRaw", "JobID", "State", "ExitCode", "Partition", "AllocCPUS",
        "Submit", "Start", "End", "ElapsedRaw", "CPUTimeRaw", "MaxRSS", "",
    ]))
for row in rows:
    row.pop("", None)

records = {}
for job_id in job_ids:
    candidates = [row for row in rows if row["JobIDRaw"] in (job_id, f"{job_id}_1")]
    primary = next((row for row in candidates if row["JobIDRaw"] == f"{job_id}_1"), None)
    if primary is None:
        primary = next((row for row in candidates if row["JobIDRaw"] == job_id), None)
    if primary is None:
        raise SystemExit(f"missing sacct allocation row for {job_id}")
    step_rss = [row["MaxRSS"] for row in rows if row["JobIDRaw"].startswith(primary["JobIDRaw"] + ".") and row["MaxRSS"]]
    records[job_id] = {
        "job_id_raw": primary["JobIDRaw"],
        "state": primary["State"],
        "exit_code": primary["ExitCode"],
        "partition": primary["Partition"],
        "alloc_cpus": int(primary["AllocCPUS"] or 0),
        "submitted": primary["Submit"],
        "started": primary["Start"],
        "ended": primary["End"],
        "elapsed_raw_s": int(primary["ElapsedRaw"] or 0),
        "cpu_time_raw_s": int(primary["CPUTimeRaw"] or 0),
        "max_rss_steps": step_rss,
    }
json_path.write_text(json.dumps(records, indent=2, sort_keys=True) + "\n")
PY
echo "PROGRESS stage=accounting_ready path=${OUTPUT_DIR}/accounting.json"
