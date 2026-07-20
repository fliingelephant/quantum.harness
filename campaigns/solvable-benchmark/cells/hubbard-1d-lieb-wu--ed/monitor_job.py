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
parser.add_argument("--interval", type=float, default=5.0)
parser.add_argument("--max-checks", type=int, default=50)
parser.add_argument("--submitted", required=True)
args = parser.parse_args()

repo = pathlib.Path(__file__).resolve().parents[4]
cell_dir = pathlib.Path(__file__).resolve().parent
events_path = cell_dir / "monitor-events.jsonl"
run_log = cell_dir / "run.log"
last_state = None
last_log_size = -1
last_cpu_ticks = None
last_heartbeat = None
stale_heartbeats = 0
running_seen = False


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def record(event, note, **extra):
    payload = {
        "t": now(),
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
            f"{payload['t']} job={args.job_id} event={event} note={note}\n"
        )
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
    if state != last_state or state == "PENDING":
        record(
            "queue",
            f"check={check} state={state} reason={reason} category={category}",
            state=state,
            pending_reason=reason,
        )
    elif state == "RUNNING":
        record("pulse", f"check={check} state=RUNNING")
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
            progress = [
                line for line in lines if "PROGRESS" in line or "Lanczos" in line
            ]
            note = progress[-1][-500:] if progress else (
                lines[-1][-500:] if lines else "log created"
            )
            record(
                "tail-progress",
                note,
                log=str(log.relative_to(repo)),
                bytes=size,
            )
            heartbeats = [line for line in lines if "stage=heartbeat" in line]
            if heartbeats and heartbeats[-1] != last_heartbeat and state == "RUNNING":
                fields_hb = dict(
                    token.split("=", 1)
                    for token in heartbeats[-1].split()
                    if "=" in token
                )
                ticks_text = fields_hb.get("cpu_ticks")
                if ticks_text and ticks_text.isdigit():
                    cpu_ticks = int(ticks_text)
                    if last_cpu_ticks is not None and cpu_ticks <= last_cpu_ticks:
                        stale_heartbeats += 1
                    else:
                        stale_heartbeats = 0
                    last_cpu_ticks = cpu_ticks
                    if stale_heartbeats >= 2:
                        record(
                            "stall",
                            f"two heartbeats without CPU accumulation cpu_ticks={cpu_ticks}",
                        )
                        raise SystemExit(3)
                last_heartbeat = heartbeats[-1]
            last_log_size = size

    if state.startswith("not-in-queue"):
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
