#!/usr/bin/env python3
"""Record queue, progress-tail, utilization, accounting, and fetch events for one job."""

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument("run")
parser.add_argument("job_id", type=int)
parser.add_argument("--submitted", required=True)
parser.add_argument("--interval", type=float, default=15.0)
parser.add_argument("--max-checks", type=int, default=720)
args = parser.parse_args()
os.environ.setdefault("HARNESS_CLUSTER_PROFILE", "hpc2")
repo = pathlib.Path(__file__).resolve().parents[4]
cell_dir = pathlib.Path(__file__).resolve().parent
events_path = cell_dir / f"monitor-{args.run}.jsonl"
run_log = cell_dir / "run.log"
remote_log = f"/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--qcs/job-{args.job_id}.out"
last_state, last_log, last_cpu = None, "", None
quiet_checks = 0
running_seen = False


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def record(event, note, **extra):
    payload = {"t": stamp(), "job_id": args.job_id, "run": args.run, "event": event, "note": note, **extra}
    with events_path.open("a") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")
    with run_log.open("a") as handle:
        handle.write(f"{payload['t']} job={args.job_id} event={event} note={note}\n")
    print(json.dumps(payload, sort_keys=True), flush=True)


record("submitted", f"submitted_at={args.submitted}")
for check in range(1, args.max_checks + 1):
    status = subprocess.run([str(repo / "scripts/harness_slurm.sh"), "status", str(args.job_id)], cwd=repo, text=True, capture_output=True, check=True)
    fields = {}
    for line in status.stdout.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    state, reason, category = fields.get("state", "unknown"), fields.get("reason"), fields.get("category")
    if state != last_state or state == "PENDING":
        record("queue-check", f"check={check} state={state} reason={reason} category={category}", state=state, pending_reason=reason)
    if state == "RUNNING" and not running_seen:
        running_seen = True
        record("PD->R", f"check={check} first RUNNING state", state=state)
    tail = subprocess.run(["ssh", "-o", "BatchMode=yes", "hpc2", f"tail -n 200 '{remote_log}' 2>/dev/null || true"], text=True, capture_output=True, check=True).stdout
    if tail != last_log:
        progress = [line for line in tail.splitlines() if "PROGRESS" in line]
        note = progress[-1][-1200:] if progress else (tail.splitlines()[-1][-1200:] if tail.splitlines() else "log created")
        record("tail-progress", note, remote_log=remote_log, bytes=len(tail.encode()))
        last_log, quiet_checks = tail, 0
    elif state == "RUNNING":
        quiet_checks += 1
        if quiet_checks >= 3:
            utilization = subprocess.run(["ssh", "-o", "BatchMode=yes", "hpc2", f"/opt/slurm/bin/sstat -j {args.job_id}.batch --format=JobID,AveCPU,MaxRSS -P -n 2>/dev/null || true"], text=True, capture_output=True, check=True).stdout.strip()
            event = "stall" if utilization and utilization == last_cpu else "periodic-check"
            record(event, f"no new output for {quiet_checks} checks; utilization={utilization}")
            last_cpu, quiet_checks = utilization, 0
    if state.startswith("not-in-queue"):
        record("terminal", f"check={check} scheduler entry left squeue")
        break
    last_state = state
    time.sleep(args.interval)
else:
    record("monitor-timeout", f"still queued/running after {args.max_checks} checks")
    raise SystemExit(2)

sacct_output = ""
for _ in range(6):
    sacct_output = subprocess.run(["ssh", "-o", "BatchMode=yes", "hpc2", f"/opt/slurm/bin/sacct -j {args.job_id} -X -n -P --format=JobIDRaw,State,ExitCode,AllocCPUS,ElapsedRaw,CPUTimeRaw,Start,End,MaxRSS"], text=True, capture_output=True, check=True).stdout.strip()
    if sacct_output:
        break
    time.sleep(2)
record("sacct", sacct_output)
(cell_dir / f"sacct-{args.job_id}.txt").write_text(sacct_output + "\n")
fetch = subprocess.run([str(repo / "scripts/harness_slurm.sh"), "fetch", args.run], cwd=repo, text=True, capture_output=True)
record("fetch" if fetch.returncode == 0 else "fetch-failed", (fetch.stdout + fetch.stderr).strip()[-1200:])
raise SystemExit(fetch.returncode)
