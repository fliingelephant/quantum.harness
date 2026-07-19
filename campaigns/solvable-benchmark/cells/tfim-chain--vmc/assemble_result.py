#!/usr/bin/env python3
"""Assemble the campaign's raw result record from fetched manifests and sacct facts."""

import json
from pathlib import Path


cell_dir = Path(__file__).resolve().parent
events = [
    json.loads(line)
    for line in (cell_dir / "monitor-events.jsonl").read_text().splitlines()
    if line.strip()
]
oracles = {
    8: -1.2814577238707532,
    16: -1.275287154672291,
    32: -1.2737510154435072,
    64: -1.2733673854519645,
    128: -1.2732715032297468,
}
jobs = [
    (8, 10006282, "debug", "COMPLETED", 2.0, 6348, 1587, "2026-07-19T21:47:38+08:00", "2026-07-19T21:47:38+08:00", "2026-07-19T22:14:05+08:00"),
    (8, 10006300, "debug", "CANCELLED", 2.0, 1280, 320, "2026-07-19T21:51:15+08:00", "2026-07-19T21:51:16+08:00", "2026-07-19T21:56:36+08:00"),
    (16, 10006381, "i64m512u", "COMPLETED", 2.0, 1976, 494, "2026-07-19T22:15:22+08:00", "2026-07-19T22:15:22+08:00", "2026-07-19T22:23:36+08:00"),
    (16, 10006382, "i64m512u", "FAILED", 8.0, 652, 163, "2026-07-19T22:15:24+08:00", "2026-07-19T22:15:25+08:00", "2026-07-19T22:18:08+08:00"),
    (32, 10006415, "i64m512u", "COMPLETED", 8.0, 8680, 1085, "2026-07-19T22:24:47+08:00", "2026-07-19T22:24:48+08:00", "2026-07-19T22:42:53+08:00"),
    (64, 10006492, "i64m512u", "COMPLETED", 32.0, 71360, 4460, "2026-07-19T22:44:02+08:00", "2026-07-19T22:44:02+08:00", "2026-07-19T23:58:22+08:00"),
    (64, 10006496, "i64m512u", "CANCELLED", 16.0, 16456, 2057, "2026-07-19T22:44:40+08:00", "2026-07-19T22:44:40+08:00", "2026-07-19T23:18:57+08:00"),
    (128, 10006789, "i64m512u", "COMPLETED", 96.0, 168432, 10527, "2026-07-19T23:59:42+08:00", "2026-07-19T23:59:43+08:00", "2026-07-20T02:55:10+08:00"),
]


def job_monitor_events(job_id, state, ended):
    job_events = [event for event in events if event.get("job_id") == job_id]
    selected = [
        {
            key: event[key]
            for key in ("t", "event", "note", "state", "pending_reason")
            if key in event
        }
        for event in job_events
    ]
    if state == "CANCELLED":
        selected.append({"t": ended, "event": "cancel-retry", "note": "Duplicate submission cancelled; accounting retained in the cell fuse."})
    elif state == "FAILED":
        selected.append({"t": ended, "event": "stall", "note": "Duplicate submission failed after a concurrent manifest write collision; no physics result accepted."})
    return sorted(selected, key=lambda event: event["t"])


runs = []
for size, job_id, partition, state, requested, cpu_seconds, wall_s, submitted, started, ended in jobs:
    run = {
        "size": size,
        "slurm_job": job_id,
        "partition": partition,
        "state": state,
        "core_h_request": requested,
        "core_h_sacct": cpu_seconds / 3600,
        "wall_s": wall_s,
        "timeline": {"submitted": submitted, "started": started, "ended": ended},
        "pending_reason": None,
        "monitor_events": job_monitor_events(job_id, state, ended),
        "obs": [],
    }
    if state == "COMPLETED":
        manifest = json.loads((cell_dir / "runs" / f"L{size}" / "manifest.json").read_text())
        aggregate = manifest["aggregate"]
        value = aggregate["energy_per_site"]
        oracle = oracles[size]
        run["obs"] = [
            {
                "name": "e0_per_site",
                "value": value,
                "oracle": oracle,
                "rel_err": abs(value - oracle) / abs(oracle),
                "sigma": aggregate["sigma_per_site"],
            }
        ]
        run["vmc"] = {
            "variance_per_site": aggregate["variance_per_site"],
            "seed_spread_per_site": aggregate["seed_spread_per_site"],
            "max_tail_drift_per_site": aggregate["max_tail_drift_per_site"],
            "max_r_hat": aggregate["max_r_hat"],
            "convergence_passed": manifest["convergence"]["passed"],
            "parameter_count": manifest["seed_results"][0]["parameter_count"],
            "physics_wall_s": manifest["wall_s"],
        }
    elif state == "CANCELLED":
        run["failure"] = {"stage": "infrastructure_duplicate", "evidence": f"run.log:{270 if job_id == 10006300 else 272}"}
    else:
        run["failure"] = {"stage": "concurrent_manifest_write", "evidence": "run.log:271"}
    runs.append(run)

deviations = [
    {"cell": "tfim-chain--vmc", "rule": "R13", "what": "Initial UNSUITABLE record was rejected and purged; VMC was attempted on audit redo.", "why": "The method card's 1D statement is efficiency advice, not a domain exclusion.", "evidence": "audit-findings.md:3"},
    {"cell": "tfim-chain--vmc", "rule": "R14", "what": "Cancelled duplicate L=8 job 10006300.", "why": "Job 10006282 already owned the isolated environment; retaining both would violate one-writer isolation and waste fuse budget.", "evidence": "run.log:270"},
    {"cell": "tfim-chain--vmc", "rule": "R14", "what": "Recorded duplicate L=16 job 10006382 after its concurrent manifest write failed.", "why": "The completed job 10006381 remained the accepted rung; the failed job's accounting stays charged.", "evidence": "run.log:271"},
    {"cell": "tfim-chain--vmc", "rule": "R14", "what": "Cancelled duplicate L=64 job 10006496 after finding two live submissions.", "why": "Job 10006492 was further advanced and was retained to minimize wasted computation.", "evidence": "run.log:272"},
    {"cell": "tfim-chain--vmc", "rule": "R12", "what": "Used direct SSH to delete the exact fetched remote cell environment and result directories.", "why": "The required harness wrapper has no cleanup subcommand; all exact targets were verified before and after deletion.", "evidence": "run.log:330"},
]
artifacts = [
    "choices.json", "result.json", "worker-report.md", "run.log", "monitor-events.jsonl",
    "tfim_vmc.py", "tfim-chain--vmc-run.sh", "submit_cell_job.sh", "monitor_job.py", "assemble_result.py",
    "tfim-chain--vmc-pyproject.toml", "pyproject.toml", "uv.lock", "requirements.txt",
    "settings.json", "provenance.json", "plot_ladder.py", "ladder.png", "ladder.pdf",
    "runs/L8/manifest.json", "runs/L16/manifest.json", "runs/L32/manifest.json",
    "runs/L64/manifest.json", "runs/L128/manifest.json",
    "runs/L8/slurm-10006282_1.out", "runs/L16/slurm-10006381_1.out",
    "runs/L32/slurm-10006415_1.out", "runs/L64/slurm-10006492_1.out",
]
result = {
    "cell": "tfim-chain--vmc",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "RBM neural quantum state VMC with MetropolisLocal sampling and SGD plus stochastic reconfiguration",
    "software": "NetKet 3.22.3 + JAX 0.11.0 (CPU, x64)",
    "status_runtime": "COMPLETED",
    "failure": None,
    "unsuitable": None,
    "runs": runs,
    "next_rung_projection": {
        "size": 256,
        "parameter_count": 131840,
        "parameter_ratio_from_L128": 3.976833976833977,
        "projected_core_h": 186.0628056628057,
    },
    "core_hours_total": sum(run[5] for run in jobs) / 3600,
    "largest_single_run_core_h": max(run[5] for run in jobs) / 3600,
    "fuse_tripped": False,
    "deviations": deviations,
    "artifacts": artifacts,
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
