#!/usr/bin/env python3
"""R14 monitor for one LTRG submission."""

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import time


parser = argparse.ArgumentParser()
parser.add_argument("run")
parser.add_argument("job_id", type=int)
parser.add_argument("--submitted", required=True)
parser.add_argument("--initial-state", default="unknown")
parser.add_argument("--initial-reason", default="None")
parser.add_argument("--interval", type=float, default=10.0)
parser.add_argument("--max-checks", type=int, default=60)
args = parser.parse_args()

repo = pathlib.Path(__file__).resolve().parents[4]
cell_dir = pathlib.Path(__file__).resolve().parent
events_path = cell_dir / "monitor-events.jsonl"
run_log = cell_dir / "run.log"
remote_log = f"/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--ltrg/job-{args.job_id}.out"
last_state = None
last_log = ""
last_cpu = None
stagnant_checks = 0
running_seen = False
pending_reason = args.initial_reason if args.initial_state == "PENDING" else None


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def record(event, note, **extra):
    payload = {
        "t": stamp(),
        "job_id": args.job_id,
        "run": args.run,
        "event": event,
        "note": note,
        **extra,
    }
    with events_path.open("a") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")
    with run_log.open("a") as handle:
        handle.write(
            f"{payload['t']} job={args.job_id} run={args.run} "
            f"event={event} note={note}\n"
        )
    print(json.dumps(payload, sort_keys=True), flush=True)


record("submitted", f"submitted_at={args.submitted}")
record(
    "initial-status",
    f"state={args.initial_state} reason={args.initial_reason}",
    state=args.initial_state,
    pending_reason=pending_reason,
)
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
    if state == "PENDING":
        pending_reason = reason
    record(
        "queue" if state != last_state else "queue-pulse",
        f"check={check} state={state} reason={reason} category={category}",
        state=state,
        pending_reason=reason,
    )
    if state == "RUNNING" and not running_seen:
        running_seen = True
        record("PD->R", f"check={check} first RUNNING state", state=state)

    tail = subprocess.run(
        [
            "ssh",
            "-o",
            "BatchMode=yes",
            "hpc2",
            f"if test -f {remote_log}; then tail -n 120 {remote_log}; fi",
        ],
        text=True,
        capture_output=True,
        check=True,
    ).stdout
    if tail != last_log:
        lines = tail.splitlines()
        progress = [
            line for line in lines if "PROGRESS" in line or "ENV_READY" in line or "FINAL" in line
        ]
        note = progress[-1][-900:] if progress else (lines[-1][-900:] if lines else "log created")
        record("tail-progress", note, remote_log=remote_log, bytes=len(tail.encode()))
        last_log = tail
        stagnant_checks = 0
    elif state == "RUNNING":
        utilization = subprocess.run(
            [
                "ssh",
                "-o",
                "BatchMode=yes",
                "hpc2",
                f"/opt/slurm/bin/sstat -j {args.job_id}.batch --format=JobID,AveCPU,MaxRSS -P -n 2>/dev/null || true",
            ],
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()
        if utilization == last_cpu:
            stagnant_checks += 1
        else:
            stagnant_checks = 0
        event = "stall" if stagnant_checks >= 1 else "cpu-pulse"
        record(event, f"no new output; utilization={utilization}")
        last_cpu = utilization

    if state.startswith("not-in-queue"):
        record("left-queue", f"check={check} scheduler entry left squeue")
        break
    last_state = state
    time.sleep(args.interval)
else:
    record("monitor-timeout", f"still queued/running after {args.max_checks} checks")
    raise SystemExit(2)

subprocess.run(
    [str(repo / "scripts/harness_slurm.sh"), "fetch", args.run],
    cwd=repo,
    text=True,
    check=True,
)
sacct = subprocess.run(
    [
        "ssh",
        "-o",
        "BatchMode=yes",
        "hpc2",
        (
            f"/opt/slurm/bin/sacct -j {args.job_id} "
            "--format=JobIDRaw,State,ExitCode,AllocCPUS,ElapsedRaw,CPUTimeRaw,Submit,Start,End,MaxRSS -P -n"
        ),
    ],
    text=True,
    capture_output=True,
    check=True,
).stdout
result_dir = repo / "results" / args.run
result_dir.mkdir(parents=True, exist_ok=True)
(result_dir / "sacct.txt").write_text(sacct)
record("sacct", sacct.splitlines()[0] if sacct.splitlines() else "no sacct row", pending_reason=pending_reason)
