#!/bin/bash
set -euo pipefail

RUN_SPEC="${HARNESS_RUN_SPEC:?HARNESS_RUN_SPEC is required}"
RUN_NAME="$(basename "$(dirname "$RUN_SPEC")")"
OUTPUT_DIR="results/${RUN_NAME}/cells/accounting"
mkdir -p "$OUTPUT_DIR"
JOB_IDS="$(python3 - "$RUN_SPEC" <<'PY'
import json
import sys

print(",".join(str(job) for job in json.load(open(sys.argv[1]))["job_ids"]))
PY
)"
echo "PROGRESS stage=accounting_start job_ids=$JOB_IDS"
/opt/slurm/bin/sacct \
    -j "$JOB_IDS" \
    -X \
    -n \
    -P \
    --units=K \
    --format=JobIDRaw,State,ExitCode,AllocCPUS,ElapsedRaw,CPUTimeRAW,Submit,Start,End,Partition,MaxRSS \
    > "$OUTPUT_DIR/sacct-raw.psv"
python3 - "$OUTPUT_DIR" "$JOB_IDS" <<'PY'
import json
import pathlib
import sys

output_dir = pathlib.Path(sys.argv[1])
payload = {
    "status": "ok",
    "job_ids": [int(value) for value in sys.argv[2].split(",")],
    "sacct": "sacct-raw.psv",
}
(output_dir / "manifest.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY
echo "PROGRESS stage=accounting_complete output=$OUTPUT_DIR/sacct-raw.psv"
