#!/usr/bin/env python3
"""Cancel the active rung after its measured convergence projection exceeds R2."""

import datetime as dt
import json
import pathlib
import subprocess


job = 10007908
run = "ising-2d-onsager--qcs-L4"
cell_dir = pathlib.Path(__file__).resolve().parent
events_path = cell_dir / f"monitor-{run}.jsonl"
run_log = cell_dir / "run.log"

sstat = subprocess.run(
    [
        "ssh",
        "-o",
        "BatchMode=yes",
        "hpc2",
        f"/opt/slurm/bin/sstat -j {job}.batch --format=JobID,AveCPU,MaxRSS -P -n",
    ],
    check=True,
    text=True,
    capture_output=True,
).stdout.strip()

hours, minutes, seconds = sstat.split("|")[1].split(":")
cpu_h = (int(hours) * 3600 + int(minutes) * 60 + int(seconds)) / 3600.0
depth_factor = (4 + 6 + 8 + 10) / 4
projected = cpu_h * depth_factor
if projected <= 100.0:
    raise RuntimeError(f"projection {projected} does not exceed R2")

stamp = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
event = {
    "t": stamp,
    "job_id": job,
    "run": run,
    "event": "budget-projection",
    "note": (
        f"sstat={sstat}; measured_core_h={cpu_h:.9f}; "
        f"declared_depth_work_factor={depth_factor:.9f}; projected_core_h={projected:.9f}>100"
    ),
}
with events_path.open("a") as handle:
    handle.write(json.dumps(event, sort_keys=True) + "\n")
with run_log.open("a") as handle:
    handle.write(f"{stamp} job={job} event=budget-projection note={event['note']}\n")
print(json.dumps(event, sort_keys=True), flush=True)

subprocess.run(
    ["ssh", "-o", "BatchMode=yes", "hpc2", f"/opt/slurm/bin/scancel {job}"],
    check=True,
)
stamp = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
event = {
    "t": stamp,
    "job_id": job,
    "run": run,
    "event": "cancel-budget",
    "note": "cancelled after the measured declared-ladder projection exceeded 100 core-hours",
}
with events_path.open("a") as handle:
    handle.write(json.dumps(event, sort_keys=True) + "\n")
with run_log.open("a") as handle:
    handle.write(f"{stamp} job={job} event=cancel-budget note={event['note']}\n")
print(json.dumps(event, sort_keys=True), flush=True)
