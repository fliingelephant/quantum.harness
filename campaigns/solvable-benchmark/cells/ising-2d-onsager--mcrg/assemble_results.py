#!/usr/bin/env python3
"""Assemble campaign evidence from fetched manifests, monitor logs, and sacct."""

from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path


CELL = "ising-2d-onsager--mcrg"
BASE_COMMIT = "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"
ROOT = Path(__file__).resolve().parents[4]
CELL_DIR = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def walltime_seconds(value):
    days = 0
    if "-" in value:
        day, value = value.split("-", 1)
        days = int(day)
    parts = [int(part) for part in value.split(":")]
    if len(parts) == 3:
        hours, minutes, seconds = parts
    else:
        hours, minutes, seconds = 0, parts[0], parts[1]
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def accounting(job):
    lines = (CELL_DIR / f"sacct-{job}.txt").read_text().splitlines()
    parent = next(line for line in lines if line.split("|", 1)[0] == str(job))
    fields = parent.split("|")
    return {
        "state": fields[1],
        "exit_code": fields[2],
        "cpu_time_raw": int(fields[3]),
        "elapsed_raw": int(fields[4]),
        "started": fields[5],
        "ended": fields[6],
        "max_rss": fields[7] if len(fields) > 7 else "",
    }


def events(job):
    path = CELL_DIR / f"monitor-{job}.jsonl"
    data = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    normalized = []
    for event in data:
        normalized.append({
            "t": event["t"],
            "event": event["event"],
            "note": event["note"],
        })
    return data, normalized


def observable(name, value, oracle, sigma):
    return {
        "name": name,
        "value": float(value),
        "oracle": float(oracle),
        "rel_err": float(abs(value - oracle) / abs(oracle)),
        "sigma": None if sigma is None else float(sigma),
    }


def main():
    submissions = []
    for path in CELL_DIR.glob("submission-*.json"):
        payload = json.loads(path.read_text())
        if payload["run_id"].startswith(CELL):
            submissions.append(payload)
    submissions.sort(key=lambda item: item["slurm_job"])
    runs = []
    for submission in submissions:
        job = submission["slurm_job"]
        sacct = accounting(job)
        raw_events, monitor_events = events(job)
        pending = next((item.get("reason") for item in raw_events if item["event"] == "pending"), None)
        manifest_path = RESULTS / submission["run_id"] / "manifest.json"
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else None
        obs = []
        if manifest and re.fullmatch(rf"{CELL}-L\d+(?:-cpu)?", submission["run_id"]):
            measured = manifest["observables"]
            obs = [
                observable("critical_temperature", measured["critical_temperature_estimate"]["value"], 2.269185314213022, None),
                observable("y_t", measured["y_t"]["value"], 1.0, measured["y_t"]["sigma"]),
                observable("y_h", measured["y_h"]["value"], 1.875, measured["y_h"]["sigma"]),
                observable("beta_exponent", measured["beta_exponent"]["value"], 0.125, measured["beta_exponent"]["sigma"]),
            ]
        # Smoke and throughput probes are implementation evidence rather than
        # physics measurements, so they deliberately carry no observables.
        evidence = {
            "manifest": f"results/{submission['run_id']}/manifest.json" if manifest else None,
            "sacct": f"sacct-{job}.txt",
            "slurm_state": sacct["state"],
            "exit_code": sacct["exit_code"],
        }
        if manifest:
            evidence.update({
                "flow_rel_drift": manifest["flow_rel_drift"],
                "bias_residual_per_block_site": manifest["measurement"]["bias_residual_per_block_site"],
                "basis_even": manifest["measurement"]["even"],
                "basis_odd": manifest["measurement"]["odd"],
            })
        else:
            evidence["failure_log"] = f"results/{submission['run_id']}/slurm-{job}.out"
        runs.append({
            "size": submission["size"],
            "slurm_job": job,
            "partition": submission["partition"],
            "core_h_request": submission["cpus"] * walltime_seconds(submission["walltime_request"]) / 3600,
            "core_h_sacct": sacct["cpu_time_raw"] / 3600,
            "wall_s": sacct["elapsed_raw"],
            "timeline": {
                "submitted": submission["submitted"],
                "started": sacct["started"],
                "ended": sacct["ended"],
            },
            "pending_reason": pending,
            "monitor_events": monitor_events,
            "obs": obs,
            "evidence": evidence,
        })

    deviations = [
        {
            "cell": CELL,
            "rule": "R14",
            "what": "First GPU smoke sbatch was rejected before job creation because 16 requested CPUs exceeded hpc2's 8-CPU-per-GPU limit; retried once with 8 CPUs.",
            "why": "The active cluster profile did not encode the scheduler's per-GPU CPU ceiling; the retry used the limit reported verbatim by sbatch and did not alter the physics method.",
            "evidence": "submission-rejection.log:1",
        },
        {
            "cell": CELL,
            "rule": "R15",
            "what": "The first two-core diagnostic inherited the queued GPU run's shared environment because harness_slurm.sh appended --export=ALL after the requested run-specific export; it failed before physics and was retried once with a job-name-addressed immutable environment file.",
            "why": "The shared active.env design was unsafe for concurrent queued jobs. Binding each submitted job name to its own cell-private environment removes the race without changing MCRG.",
            "evidence": "results/ising-2d-onsager--mcrg-probe-cpu2-L45/slurm-10007837.out:17",
        },
        {
            "cell": CELL,
            "rule": "R14",
            "what": "Submitted a same-method two-core production rung after the A40 rung exceeded its settle window, then cancelled the unstarted A40 job directly because harness_slurm.sh exposes no cancellation subcommand.",
            "why": "The A40 queue's earliest declared release was about 41 hours away, with no start estimate or CPU accumulation, while a measured two-core probe projected L=45 below the 100 core-hour ceiling. The cancellation consumed zero core-hours; both submissions and the cancellation remain in the evidence.",
            "evidence": "queue-audit.txt:1",
        },
    ]
    total = sum(run["core_h_sacct"] for run in runs)
    ladder_stop = json.loads((CELL_DIR / "ladder-stop.json").read_text())
    payload = {
        "cell": CELL,
        "base_commit": BASE_COMMIT,
        "worker_model": "gpt-5.6-sol",
        "method_route": "variational bias-potential MCRG with b=3 majority blocking and even/odd RG-Jacobian sectors",
        "software": "Python 3.11 + JAX 0.4.38 (CUDA 12 for production)",
        "status_runtime": "COMPLETED",
        "failure": None,
        "unsuitable": None,
        "runs": runs,
        "core_hours_total": total,
        "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
        "fuse_tripped": total >= 200.0,
        "ladder_stop": ladder_stop,
        "deviations": deviations,
        "artifacts": [
            "vmcrg.py", "pyproject.toml", "uv.lock", "run.log",
            "ladder.png", "ladder.pdf", "choices.json", "worker-report.md",
        ],
    }
    (CELL_DIR / "result.json").write_text(json.dumps(payload, indent=2) + "\n")
    (CELL_DIR / "deviations-cell.json").write_text(json.dumps(deviations, indent=2) + "\n")


if __name__ == "__main__":
    main()
