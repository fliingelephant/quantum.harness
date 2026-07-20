#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import pathlib
import subprocess
import time

parser = argparse.ArgumentParser()
parser.add_argument("run")
parser.add_argument("job_id", type=int)
parser.add_argument("--interval", type=float, default=10.0)
parser.add_argument("--max-checks", type=int, default=60)
parser.add_argument("--submitted", required=True)
parser.add_argument("--continuation", action="store_true")
args = parser.parse_args()

repo = pathlib.Path(__file__).resolve().parents[4]
cell_dir = pathlib.Path(__file__).resolve().parent
events_path = cell_dir / "monitor-events.jsonl"
run_log = cell_dir / "run.log"
last_state = None
last_log_size = -1
running_seen = False
pending_reason = None

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")

def record(event, note, **extra):
    payload = {"t": now(), "job_id": args.job_id, "run": args.run, "event": event, "note": note, **extra}
    with events_path.open("a") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")
    with run_log.open("a") as handle:
        handle.write(f"{payload['t']} job={args.job_id} event={event} note={note}\n")
    print(json.dumps(payload, sort_keys=True), flush=True)

record("monitoring-resumed" if args.continuation else "submitted", f"submitted_at={args.submitted}")
for check in range(1, args.max_checks + 1):
    status = subprocess.run(
        [str(repo / "scripts/harness_slurm.sh"), "status", str(args.job_id)],
        cwd=repo,
        text=True,
        capture_output=True,
        check=True,
    )
    fields = {}
    for line in status.stdout.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    state = fields.get("state", "unknown")
    reason = fields.get("reason")
    category = fields.get("category")
    if state == "PENDING" and reason not in (None, "None"):
        pending_reason = reason
    if state != last_state or state == "PENDING":
        record("queue", f"check={check} state={state} reason={reason} category={category}", state=state, pending_reason=reason)
    if state == "RUNNING" and not running_seen:
        running_seen = True
        record("PD->R", f"check={check} first RUNNING state", state=state)

    subprocess.run(
        [str(repo / "scripts/harness_slurm.sh"), "fetch", args.run],
        cwd=repo,
        text=True,
        capture_output=True,
        check=False,
    )
    logs = sorted((repo / "results" / args.run).glob("slurm-*.out"))
    if logs:
        log = logs[-1]
        size = log.stat().st_size
        if size > last_log_size:
            lines = log.read_text(errors="replace").splitlines()
            progress = [line for line in lines if "PROGRESS" in line or "Lanczos iteration" in line]
            note = progress[-1][-500:] if progress else (lines[-1][-500:] if lines else "log created")
            record("tail-progress", note, log=str(log.relative_to(repo)), bytes=size)
            last_log_size = size

    if state.startswith("not-in-queue"):
        record("left-queue", f"check={check} scheduler entry left squeue", pending_reason=pending_reason)
        break
    last_state = state
    time.sleep(args.interval)
else:
    record("monitor-window-ended", f"job remains in queue after {args.max_checks} checks; continue monitoring in a new window")
    raise SystemExit(2)

subprocess.run([str(repo / "scripts/harness_slurm.sh"), "fetch", args.run], cwd=repo, text=True, check=True)
