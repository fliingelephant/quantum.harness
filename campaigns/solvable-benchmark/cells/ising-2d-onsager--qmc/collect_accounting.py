#!/usr/bin/env python3
"""Capture machine-readable sacct evidence for all Slurm jobs in this cell."""

import argparse
import csv
import json
import subprocess
from io import StringIO
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument("job_ids", nargs="+", type=int)
args = parser.parse_args()

fmt = "JobID,State,ExitCode,ElapsedRaw,CPUTimeRaw,MaxRSS,Submit,Start,End,Partition,ReqCPUS"
records = {}
for job_id in args.job_ids:
    command = (
        f"/opt/slurm/bin/sacct -j {job_id} --format={fmt} -P -X"
    )
    output = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "hpc2", f"bash -lc '{command}'"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    ).stdout
    rows = list(csv.DictReader(StringIO(output), delimiter="|"))
    row = next(row for row in rows if row["JobID"] == str(job_id))
    records[str(job_id)] = {
        "state": row["State"],
        "exit_code": row["ExitCode"],
        "wall_s": int(row["ElapsedRaw"]),
        "cpu_time_raw": int(row["CPUTimeRAW"]),
        "max_rss": row["MaxRSS"] or None,
        "submitted": row["Submit"] + "+08:00",
        "started": row["Start"] + "+08:00",
        "ended": row["End"] + "+08:00",
        "partition": row["Partition"],
        "req_cpus": int(row["ReqCPUS"]),
    }

path = Path(__file__).resolve().parent / "accounting.json"
path.write_text(json.dumps(records, indent=2) + "\n")
print(path)
