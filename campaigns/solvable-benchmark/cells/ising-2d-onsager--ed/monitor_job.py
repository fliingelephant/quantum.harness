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
parser.add_argument("--interval", type=float, default=2.0)
parser.add_argument("--max-checks", type=int, default=60)
parser.add_argument("--submitted", required=True)
args = parser.parse_args()

repo = pathlib.Path(__file__).resolve().parents[4]
cell_dir = pathlib.Path(__file__).resolve().parent
events_path = cell_dir / f"monitor-{args.job_id}.jsonl"
aggregate_events_path = cell_dir / "monitor-events.jsonl"
run_log = cell_dir / "run.log"
last_state = None
last_log_size = -1
running_seen = False
pending_reason = None


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def record(event, note, **extra):
    payload = {"t": now(), "job_id": args.job_id, "run": args.run, "event": event, "note": note, **extra}
    line = json.dumps(payload, sort_keys=True) + "\n"
    with events_path.open("a") as handle:
        handle.write(line)
    with aggregate_events_path.open("a") as handle:
        handle.write(line)
    with run_log.open("a") as handle:
        handle.write(f"{payload['t']} job={args.job_id} event={event} note={note}\n")
    print(json.dumps(payload, sort_keys=True), flush=True)


record("submitted", f"submitted_at={args.submitted}")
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
    if state == "PENDING" and reason:
        pending_reason = pending_reason or reason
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
            progress = [line for line in lines if "PROGRESS" in line]
            note = progress[-1][-500:] if progress else (lines[-1][-500:] if lines else "log created")
            record("tail-progress", note, log=str(log.relative_to(repo)), bytes=size)
            last_log_size = size
        elif state == "RUNNING":
            pulse = subprocess.run(
                ["ssh", "hpc2", f"bash -lc '/opt/slurm/bin/sstat -j {args.job_id}.batch --format=JobID,AveCPU,MaxRSS -n -P'"],
                text=True,
                capture_output=True,
                check=False,
            ).stdout.strip()
            record("cpu-pulse", pulse or "sstat returned no active step")

    if state.startswith("not-in-queue"):
        if not running_seen:
            record("PD->R", "job left queue before first state sample; final sacct timeline supplies start evidence")
        record("left-queue", f"check={check} scheduler entry left squeue")
        break
    last_state = state
    time.sleep(args.interval)
else:
    record("monitor-timeout", f"still queued after {args.max_checks} checks")
    raise SystemExit(2)

subprocess.run(
    [str(repo / "scripts/harness_slurm.sh"), "fetch", args.run],
    cwd=repo,
    text=True,
    check=True,
)
(cell_dir / f"pending-{args.job_id}.txt").write_text((pending_reason or "") + "\n")

