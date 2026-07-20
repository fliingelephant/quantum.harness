#!/usr/bin/env python3
"""R14 monitor using harness status/fetch plus required live tail and CPU pulses."""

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
parser.add_argument("--interval", type=float, default=10.0)
parser.add_argument("--max-checks", type=int, default=360)
parser.add_argument("--resume", action="store_true")
args = parser.parse_args()

repo = pathlib.Path(__file__).resolve().parents[4]
cell_dir = pathlib.Path(__file__).resolve().parent
events_path = cell_dir / "monitor-events.jsonl"
run_log = cell_dir / "run.log"
remote_log = (
    "/hpc2hdd/home/hzhou361/harness-runs/"
    f"hubbard-1d-lieb-wu--ltrg/job-{args.job_id}.out"
)
last_state = None
last_log = ""
last_growth_check = 0
last_utilization = None
running_seen = False
pending_reason = None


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


if args.resume:
    prior = []
    if events_path.exists():
        prior = [
            json.loads(line)
            for line in events_path.read_text().splitlines()
            if line.strip() and json.loads(line).get("job_id") == args.job_id
        ]
    running_seen = any(item.get("event") == "PD->R" for item in prior)
    prior_reasons = [item.get("pending_reason") for item in prior if item.get("pending_reason")]
    pending_reason = prior_reasons[-1] if prior_reasons else None
    record("monitor-resume", "reattached after local monitor transport failure")
else:
    record("submitted", f"submitted_at={args.submitted}")
for check in range(1, args.max_checks + 1):
    status = subprocess.run(
        [str(repo / "scripts/harness_slurm.sh"), "status", str(args.job_id)],
        cwd=repo,
        text=True,
        capture_output=True,
        check=False,
    )
    if status.returncode != 0:
        record("transport-retry", f"status exit={status.returncode}; check={check}")
        time.sleep(args.interval)
        continue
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
    if state != last_state or state == "PENDING":
        record(
            "queue",
            f"check={check} state={state} reason={reason} category={category}",
            state=state,
            pending_reason=reason,
        )
    if state == "RUNNING" and not running_seen:
        running_seen = True
        record("PD->R", f"check={check} first RUNNING state", state=state)

    tail_result = subprocess.run(
        [
            "ssh",
            "-o",
            "BatchMode=yes",
            "hpc2",
            f"if test -f {remote_log}; then tail -n 120 {remote_log}; fi",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    if tail_result.returncode != 0:
        record("transport-retry", f"tail exit={tail_result.returncode}; check={check}")
        last_state = state
        time.sleep(args.interval)
        continue
    tail = tail_result.stdout
    if tail != last_log:
        lines = tail.splitlines()
        progress = [
            line
            for line in lines
            if "PROGRESS" in line or "ENV_READY" in line or "FINAL" in line
        ]
        note = progress[-1][-900:] if progress else (lines[-1][-900:] if lines else "log created")
        record("tail-progress", note, remote_log=remote_log, bytes=len(tail.encode()))
        last_log = tail
        last_growth_check = check
    elif state == "RUNNING" and check - last_growth_check >= 6:
        utilization = subprocess.run(
            [
                "ssh",
                "-o",
                "BatchMode=yes",
                "hpc2",
                (
                    f"/opt/slurm/bin/sstat -j {args.job_id}.batch "
                    "--format=JobID,AveCPU,MaxRSS -P -n 2>/dev/null || true"
                ),
            ],
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()
        event = "stall" if utilization == last_utilization else "pulse"
        record(event, f"no new output for 6 intervals; utilization={utilization}")
        last_utilization = utilization
        last_growth_check = check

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
            "--format=JobIDRaw,State,ExitCode,AllocCPUS,ElapsedRaw,CPUTimeRaw,"
            "Submit,Start,End,MaxRSS -P -n"
        ),
    ],
    text=True,
    capture_output=True,
    check=True,
).stdout
result_dir = repo / "results" / args.run
result_dir.mkdir(parents=True, exist_ok=True)
(result_dir / "sacct.txt").write_text(sacct)
record(
    "sacct",
    sacct.splitlines()[0] if sacct.splitlines() else "no sacct row",
    pending_reason=pending_reason,
)
