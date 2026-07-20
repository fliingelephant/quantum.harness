#!/usr/bin/env python3
"""Assemble raw scheduler, monitor, LTRG, and Lieb-Wu oracle evidence."""

import json
import os
import pathlib
import subprocess


repo = pathlib.Path(__file__).resolve().parents[4]
cell_dir = pathlib.Path(__file__).resolve().parent
records = json.loads((cell_dir / "run-records.json").read_text())
events = []
events_path = cell_dir / "monitor-events.jsonl"
if events_path.exists():
    for line in events_path.read_text().splitlines():
        if line.strip():
            events.append(json.loads(line))

oracle_env = dict(os.environ)
oracle_env["UV_CACHE_DIR"] = "/private/tmp/hubbard-ltrg-uv-cache"
oracle_process = subprocess.run(
    [
        "uv",
        "run",
        "python",
        "hubbard-1d-lieb-wu/oracle.py",
        "--U",
        "4.0",
        "--json",
    ],
    cwd=repo / ".knowledge" / "solvable",
    env=oracle_env,
    text=True,
    capture_output=True,
    check=True,
)
oracle = json.loads(oracle_process.stdout)["e0_thermodynamic"]

runs = []
for record in records:
    result_dir = repo / "results" / record["run_id"]
    sacct_lines = (result_dir / "sacct.txt").read_text().splitlines()
    main = next(
        line for line in sacct_lines if line.split("|", 1)[0] == str(record["slurm_job"])
    )
    fields = main.split("|")
    state = fields[1]
    alloc_cpus = int(fields[3])
    wall_s = int(fields[4])
    cpu_s = int(fields[5])
    submitted, started, ended = fields[6:9]
    job_events = [
        {"t": event["t"], "event": event["event"], "note": event["note"]}
        for event in events
        if event.get("job_id") == record["slurm_job"]
    ]
    pending = next(
        (
            event.get("pending_reason")
            for event in events
            if event.get("job_id") == record["slurm_job"]
            and event.get("state") == "PENDING"
            and event.get("pending_reason") not in (None, "None")
        ),
        None,
    )
    observations = []
    rung_path = result_dir / "rung.json"
    if rung_path.exists():
        rung = json.loads(rung_path.read_text())
        if record.get("kind") == "smoke":
            value = rung["points"][-1]["energy_per_site"]
            density = rung["points"][-1]["density"]
        else:
            value = rung["energy_per_site"]
            density = rung["density"]
        observations.append(
            {
                "name": "energy_per_site",
                "value": value,
                "oracle": oracle,
                "rel_err": abs((value - oracle) / oracle),
                "sigma": None,
            }
        )
        observations.append(
            {
                "name": "density",
                "value": density,
                "oracle": 1.0,
                "rel_err": abs(density - 1.0),
                "sigma": None,
            }
        )
    runs.append(
        {
            "run_id": record["run_id"],
            "size": record["size"],
            "beta": record["beta"],
            "status": state,
            "slurm_job": record["slurm_job"],
            "partition": record["partition"],
            "alloc_cpus": alloc_cpus,
            "core_h_request": record["core_h_request"],
            "core_h_sacct": cpu_s / 3600,
            "wall_s": wall_s,
            "timeline": {"submitted": submitted, "started": started, "ended": ended},
            "pending_reason": pending,
            "monitor_events": job_events,
            "obs": observations,
        }
    )

deviations = json.loads((cell_dir / "deviations-cell.json").read_text())
core_hours = sum(run["core_h_sacct"] for run in runs)
completed = [run for run in runs if run["status"].startswith("COMPLETED")]
status_runtime = "COMPLETED" if completed and completed[-1]["obs"] else "FAILED"
result = {
    "cell": "hubbard-1d-lieb-wu--ltrg",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "baseline single-layer linear-cooling LTRG with symmetric Trotter split, alternating layer absorption, SVD truncation, and logged normalization",
    "software": "ITensors.jl 0.9.30 (Julia 1.11 cell-isolated environment)",
    "status_runtime": status_runtime,
    "failure": None if status_runtime == "COMPLETED" else {"stage": "runtime", "evidence": "run.log"},
    "unsuitable": None,
    "runs": runs,
    "core_hours_total": core_hours,
    "largest_single_run_core_h": max((run["core_h_sacct"] for run in runs), default=0.0),
    "fuse_tripped": core_hours >= 200,
    "deviations": deviations,
    "artifacts": [
        "Project.toml",
        "Manifest.toml",
        "choices.json",
        "result.json",
        "worker-report.md",
        "run.log",
        "monitor-events.jsonl",
        "hubbard_ltrg.jl",
        "run_ltrg.sh",
        "submit_rung.sh",
        "monitor_job.py",
        "assemble_result.py",
        "plot_ladder.py",
        "ladder.png",
    ],
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
