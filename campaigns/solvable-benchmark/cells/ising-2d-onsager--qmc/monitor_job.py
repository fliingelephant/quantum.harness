#!/usr/bin/env python3
"""Monitor one campaign submission using wrapper status/fetch and persist R14 events."""

import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
CELL_DIR = Path(__file__).resolve().parent
RUN_NAME = "ising-2d-onsager--qmc"


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def call(*args: str) -> str:
    result = subprocess.run(
        [str(ROOT / "scripts/harness_slurm.sh"), *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=True,
    )
    return result.stdout


def record(path: Path, event: str, note: str) -> None:
    payload = {"t": now(), "event": event, "note": note}
    with path.open("a") as handle:
        handle.write(json.dumps(payload) + "\n")
    print(f"MONITOR {payload['t']} {event} {note}", flush=True)


parser = argparse.ArgumentParser()
parser.add_argument("job_id", type=int)
parser.add_argument("--interval", type=int, default=20)
args = parser.parse_args()

events = CELL_DIR / f"monitor-{args.job_id}.jsonl"
previous_state = None
last_progress_count = 0
initial_recorded = False

while True:
    status = call("status", str(args.job_id))
    if "not-in-queue" in status:
        call("fetch", RUN_NAME)
        record(events, "terminal", "left queue; fetched output for sacct classification")
        break

    fields = {}
    for line in status.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    state = fields.get("state", "UNKNOWN")
    reason = fields.get("reason")
    if not initial_recorded:
        record(events, "queue-check", f"state={state} reason={reason}")
        initial_recorded = True
    if state == "RUNNING" and previous_state != "RUNNING":
        record(events, "PD->R", f"running transition confirmed; prior reason={reason}")

    if state == "RUNNING":
        call("fetch", RUN_NAME)
        log_path = ROOT / "results" / RUN_NAME / f"slurm-{args.job_id}.out"
        if log_path.exists():
            progress = [line for line in log_path.read_text(errors="replace").splitlines() if "PROGRESS" in line]
            if progress and last_progress_count == 0:
                record(events, "tail-progress", progress[0])
            elif len(progress) > last_progress_count:
                record(events, "periodic-check", progress[-1])
            last_progress_count = len(progress)

    previous_state = state
    time.sleep(args.interval)
