#!/usr/bin/env python3
"""R14 monitor: queue transitions, progress tails, CPU accumulation, and stalls."""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def run(*args):
    return subprocess.run(args, text=True, capture_output=True, check=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    parser.add_argument("job_id", type=int)
    parser.add_argument("--interval", type=int, default=60)
    parser.add_argument("--pending-interval", type=int, default=30)
    parser.add_argument("--max-checks", type=int, default=360)
    parser.add_argument("--submitted", required=True)
    args = parser.parse_args()
    cell_dir = Path(__file__).resolve().parent
    events_path = cell_dir / f"monitor-{args.job_id}.jsonl"
    previous_state = "SUBMITTED"
    previous_progress = -1
    previous_cpu = None
    first_progress = False
    pending_reason = None

    def record(event, note, **extra):
        payload = {"t": now(), "event": event, "note": note, **extra}
        with events_path.open("a") as handle:
            handle.write(json.dumps(payload, sort_keys=True) + "\n")
        print("MONITOR " + json.dumps(payload, sort_keys=True), flush=True)

    record("submitted", f"job {args.job_id} submitted", submitted=args.submitted)
    for check in range(args.max_checks):
        status = run("scripts/harness_slurm.sh", "status", str(args.job_id))
        status_text = status.stdout.strip()
        state = "UNKNOWN"
        reason = None
        category = None
        for line in status_text.splitlines():
            if line.startswith("state:"):
                state = line.split(":", 1)[1].strip()
            elif line.startswith("reason:"):
                reason = line.split(":", 1)[1].strip()
            elif line.startswith("category:"):
                category = line.split(":", 1)[1].strip()
        if state == "PENDING":
            pending_reason = reason
            record("pending", f"reason={reason}, category={category}", state=state, reason=reason, category=category)
        elif state != previous_state:
            event = "PD->R" if previous_state == "PENDING" and state == "RUNNING" else "state-transition"
            record(event, f"{previous_state}->{state}", state=state)

        remote_log = f"/hpc2hdd/home/hzhou361/quantum.harness/results/{args.run_id}/run.log"
        tail = run("ssh", "hpc2", f"test -f {remote_log} && tail -n 40 {remote_log} || true")
        progress_lines = [line for line in tail.stdout.splitlines() if line.startswith(("PROGRESS ", "SELF_TEST ", "RUNTIME ", "RESULT "))]
        if progress_lines:
            progress_count = len(progress_lines)
            signature = hash(progress_lines[-1])
            if signature != previous_progress:
                event = "tail-progress" if first_progress else "first-progress"
                first_progress = True
                record(event, progress_lines[-1][:1000], state=state, visible_progress_lines=progress_count)
                previous_progress = signature

        accounting = run(
            "ssh", "hpc2",
            f"/opt/slurm/bin/sacct -j {args.job_id} --noheader -P --format=State,CPUTimeRaw,ElapsedRaw | head -1",
        )
        fields = accounting.stdout.strip().split("|")
        cpu_raw = None
        if len(fields) > 1:
            try:
                cpu_raw = int(fields[1])
            except ValueError:
                pass
        if state == "RUNNING" and not progress_lines and previous_cpu is not None and cpu_raw == previous_cpu:
            record("stall", "no new progress and CPUTimeRaw did not increase over one interval", cpu_time_raw=cpu_raw)
        elif state == "RUNNING":
            record("pulse", "job running; CPU accounting sampled", cpu_time_raw=cpu_raw)
        previous_cpu = cpu_raw
        previous_state = state
        if state.startswith("not-in-queue"):
            break
        time.sleep(args.pending_interval if state == "PENDING" else args.interval)
    else:
        record("monitor-timeout", f"still monitored after {args.max_checks} checks")
        raise SystemExit(2)

    record("left-queue", "job left squeue; fetch and sacct classification required", pending_reason=pending_reason)


if __name__ == "__main__":
    main()
