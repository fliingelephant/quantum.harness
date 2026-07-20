#!/usr/bin/env python3
"""Assemble raw scheduler, monitor, LTRG, and exact-oracle evidence into result.json."""

import json
import pathlib
import subprocess


repo = pathlib.Path(__file__).resolve().parents[4]
cell_dir = pathlib.Path(__file__).resolve().parent
records = json.loads((cell_dir / "run-records.json").read_text())
events = []
for line in (cell_dir / "monitor-events.jsonl").read_text().splitlines():
    if line.strip():
        events.append(json.loads(line))

runs = []
for record in records:
    result_dir = repo / "results" / record["run_id"]
    sacct_lines = (result_dir / "sacct.txt").read_text().splitlines()
    main = next(line for line in sacct_lines if line.split("|", 1)[0] == str(record["slurm_job"]))
    fields = main.split("|")
    state = fields[1]
    alloc_cpus = int(fields[3])
    wall_s = int(fields[4])
    cpu_s = int(fields[5])
    submit, started, ended = fields[6:9]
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
        oracle_process = subprocess.run(
            [
                "uv",
                "run",
                "python",
                "tfim-chain/oracle.py",
                "--L",
                str(record["size"]),
                "--h",
                "1.0",
                "--J",
                "1.0",
                "--json",
            ],
            cwd=repo / ".knowledge" / "solvable",
            text=True,
            capture_output=True,
            check=True,
        )
        oracle = json.loads(oracle_process.stdout)["e0_per_site"]
        value = rung["energy_per_site"]
        observations.append(
            {
                "name": "energy_per_site",
                "value": value,
                "oracle": oracle,
                "rel_err": abs((value - oracle) / oracle),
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
            "timeline": {"submitted": submit, "started": started, "ended": ended},
            "pending_reason": pending,
            "monitor_events": job_events,
            "obs": observations,
        }
    )

deviations = json.loads((cell_dir / "deviations-cell.json").read_text())
core_hours = sum(run["core_h_sacct"] for run in runs)
result = {
    "cell": "tfim-chain--ltrg",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "baseline single-layer linear-cooling LTRG with symmetric Trotter split, alternating layer absorption, SVD truncation, and logged normalization",
    "software": "ITensors.jl 0.9.30 (Julia 1.11 cell-isolated environment)",
    "status_runtime": "COMPLETED",
    "failure": None,
    "unsuitable": None,
    "runs": runs,
    "core_hours_total": core_hours,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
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
        "tfim_ltrg.jl",
        "run_ltrg.sh",
        "submit_rung.sh",
        "monitor_job.py",
        "assemble_results.py",
        "plot_ladder.py",
        "ladder.png",
    ],
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
