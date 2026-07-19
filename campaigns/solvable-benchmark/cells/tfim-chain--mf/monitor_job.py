#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import pathlib
import re
import subprocess
import time


ROOT = pathlib.Path(__file__).resolve().parents[4]
HARNESS = ROOT / "scripts" / "harness_slurm.sh"


def utc_now():
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def run(command):
    return subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False)


parser = argparse.ArgumentParser()
parser.add_argument("jobid", type=int)
parser.add_argument("--log", required=True)
parser.add_argument("--events", required=True)
parser.add_argument("--interval", type=float, default=5.0)
parser.add_argument("--max-checks", type=int, default=720)
args = parser.parse_args()

events_path = pathlib.Path(args.events)
events_path.parent.mkdir(parents=True, exist_ok=True)
previous_state = None
first_progress = False
pending_reason = None
last_log = ""

with events_path.open("w", encoding="utf-8") as events:
    for check in range(1, args.max_checks + 1):
        status = run([str(HARNESS), "status", str(args.jobid)])
        status_text = status.stdout + status.stderr
        state_match = re.search(r"^state:\s+(.+)$", status_text, re.MULTILINE)
        reason_match = re.search(r"^reason:\s+(.+)$", status_text, re.MULTILINE)
        category_match = re.search(r"^category:\s+(.+)$", status_text, re.MULTILINE)
        state = state_match.group(1).strip() if state_match else "UNKNOWN"
        reason = reason_match.group(1).strip() if reason_match else None
        category = category_match.group(1).strip() if category_match else None
        if pending_reason is None and state == "PENDING":
            pending_reason = reason
        event = {
            "t": utc_now(),
            "event": "PD->R",
            "note": f"check={check} state={state} reason={reason} category={category}",
        }
        events.write(json.dumps(event) + "\n")
        events.flush()
        print(json.dumps(event), flush=True)

        if state == "RUNNING" or state.startswith("not-in-queue"):
            tail = run(["ssh", "-o", "BatchMode=yes", "hpc2", f"tail -n 80 {args.log} 2>/dev/null || true"])
            log_text = tail.stdout
            progress_lines = [line for line in log_text.splitlines() if line.startswith(("progress ", "completed ", "setup "))]
            if progress_lines and (not first_progress or log_text != last_log):
                tail_event = {
                    "t": utc_now(),
                    "event": "tail-progress",
                    "note": progress_lines[-1],
                }
                events.write(json.dumps(tail_event) + "\n")
                events.flush()
                print(json.dumps(tail_event), flush=True)
                first_progress = True
            last_log = log_text

        if state.startswith("not-in-queue"):
            break
        previous_state = state
        time.sleep(args.interval)
    else:
        raise SystemExit("monitor timeout while job remains in queue")

summary = {
    "jobid": args.jobid,
    "pending_reason": pending_reason,
    "first_progress_seen": first_progress,
    "previous_state": previous_state,
}
print(json.dumps(summary), flush=True)
