#!/usr/bin/env python3
"""Build the binding raw-evidence result record from fetched manifests and sacct rows."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
CELL_DIR = Path(__file__).resolve().parent
FETCHED = ROOT / "results" / "tfim-chain--qmc" / "jobs"

ORACLE = {
    4: -1.3065629648763768,
    8: -1.2814577238707532,
    32: -1.2737510154435072,
    128: -1.2732715032297468,
}

# job, size, partition, state, submit, start, end, wall_s, CPUs, timelimit_h,
# CPUTimeRaw, pending reason, role
RAW_RUNS = [
    (10006257, 4, "debug", "FAILED", "2026-07-19T21:39:26+08:00", "2026-07-19T21:39:27+08:00", "2026-07-19T21:47:20+08:00", 473, 2, 0.5, 946, None, "environment-diagnostic"),
    (10006285, 4, "debug", "FAILED", "2026-07-19T21:48:17+08:00", "2026-07-19T21:48:18+08:00", "2026-07-19T21:48:34+08:00", 16, 2, 0.5, 32, None, "environment-diagnostic"),
    (10006290, 4, "debug", "FAILED", "2026-07-19T21:49:13+08:00", "2026-07-19T21:49:14+08:00", "2026-07-19T21:50:00+08:00", 46, 2, 0.5, 92, None, "extractor-diagnostic"),
    (10006302, 4, "debug", "FAILED", "2026-07-19T21:51:23+08:00", "2026-07-19T21:51:24+08:00", "2026-07-19T21:51:41+08:00", 17, 2, 0.5, 34, None, "environment-diagnostic"),
    (10006310, 4, "debug", "FAILED", "2026-07-19T21:52:37+08:00", "2026-07-19T21:52:38+08:00", "2026-07-19T21:53:40+08:00", 62, 2, 0.5, 124, "Priority", "checkpoint-diagnostic"),
    (10006316, 4, "debug", "COMPLETED", "2026-07-19T21:55:35+08:00", "2026-07-19T21:56:38+08:00", "2026-07-19T22:01:24+08:00", 286, 2, 0.5, 572, "MaxJobsPerAccount", "basis-diagnostic"),
    (10006330, 4, "debug", "COMPLETED", "2026-07-19T22:03:10+08:00", "2026-07-19T22:03:12+08:00", "2026-07-19T22:08:01+08:00", 289, 2, 0.5, 578, "Priority", "beta-diagnostic"),
    (10006365, 4, "debug", "COMPLETED", "2026-07-19T22:08:56+08:00", "2026-07-19T22:08:57+08:00", "2026-07-19T22:13:42+08:00", 285, 4, 0.5, 1140, "Priority", "cutoff-diagnostic"),
    (10006379, 4, "debug", "COMPLETED", "2026-07-19T22:14:48+08:00", "2026-07-19T22:14:49+08:00", "2026-07-19T22:19:43+08:00", 294, 4, 0.5, 1176, None, "accepted-smoke"),
    (10006408, 8, "i64m512u", "COMPLETED", "2026-07-19T22:22:31+08:00", "2026-07-19T22:22:31+08:00", "2026-07-19T22:27:38+08:00", 307, 4, 1.0, 1228, None, "cutoff-diagnostic"),
    (10006430, 8, "i64m512u", "COMPLETED", "2026-07-19T22:28:21+08:00", "2026-07-19T22:28:21+08:00", "2026-07-19T22:29:18+08:00", 57, 32, 0.5, 1824, None, "sweep-semantics-diagnostic"),
    (10006436, 8, "i64m512u", "COMPLETED", "2026-07-19T22:30:27+08:00", "2026-07-19T22:30:27+08:00", "2026-07-19T22:31:09+08:00", 42, 32, 0.5, 1344, None, "accepted-rung"),
    (10006446, 32, "i64m512u", "COMPLETED", "2026-07-19T22:31:46+08:00", "2026-07-19T22:31:46+08:00", "2026-07-19T22:32:55+08:00", 69, 32, 0.5, 2208, None, "accepted-rung"),
    (10006452, 128, "i64m512u", "COMPLETED", "2026-07-19T22:33:47+08:00", "2026-07-19T22:33:47+08:00", "2026-07-19T22:46:59+08:00", 792, 32, 0.5, 25344, None, "accepted-rung"),
]

EVENT_LINES = {
    10006257: (9, 10, 11), 10006285: (13, None, 14),
    10006290: (16, None, 17), 10006302: (19, None, 20),
    10006310: (23, None, 24), 10006316: (28, None, 29),
    10006330: (32, None, 33), 10006365: (35, None, 36),
    10006379: (39, None, 40), 10006408: (42, 43, 44),
    10006430: (47, None, 48), 10006436: (50, None, 51),
    10006446: (53, 54, 55), 10006452: (57, 61, 62),
}

FAILURE_NOTES = {
    10006257: "named-project package precompile layout error",
    10006285: "MPI absent as a direct environment dependency",
    10006290: "result extractor parse error after SSE completed",
    10006302: "non-idempotent MPI.install_mpiexecjl call",
    10006310: "Carlo 0.3.4 / SSE 0.1.2 checkpoint-read incompatibility",
}


def event_time(line: int | None, fallback: str) -> str:
    if line is None:
        return fallback
    return Path(CELL_DIR / "run.log").read_text().splitlines()[line - 1].split()[0]


runs = []
for (job, size, partition, state, submitted, started, ended, wall_s, cpus,
     timelimit_h, cpu_time_raw, pending, role) in RAW_RUNS:
    progress_line, periodic_line, terminal_line = EVENT_LINES[job]
    monitor_events = [{
        "t": submitted,
        "event": "queue-check",
        "note": f"PENDING: {pending}" if pending else "RUNNING on immediate wrapper status check",
    }]
    if pending:
        monitor_events.append({
            "t": started, "event": "PD->R", "note": f"pending reason {pending} cleared",
        })
    else:
        monitor_events.append({
            "t": started, "event": "PD->R", "note": "running transition confirmed",
        })
    monitor_events.append({
        "t": event_time(progress_line, started),
        "event": "tail-progress",
        "note": f"first progress evidence; run.log:{progress_line}",
    })
    if periodic_line:
        monitor_events.append({
            "t": event_time(periodic_line, started),
            "event": "periodic-check",
            "note": f"log/CPU/memory check; run.log:{periodic_line}",
        })
    monitor_events.append({
        "t": ended,
        "event": "terminal",
        "note": f"{state}; sacct CPUTimeRaw={cpu_time_raw}; run.log:{terminal_line}",
    })

    obs = []
    manifest = FETCHED / str(job) / "manifest.json"
    if manifest.exists():
        point = json.loads(manifest.read_text())["observations"][-1]
        exact = ORACLE[size]
        obs.append({
            "name": "e0_per_site",
            "value": point["energy_per_site"],
            "oracle": exact,
            "rel_err": abs(point["energy_per_site"] - exact) / abs(exact),
            "sigma": point["energy_sigma"],
        })
        obs.append({
            "name": "average_sign",
            "value": point["average_sign"],
            "oracle": 1.0,
            "rel_err": abs(point["average_sign"] - 1.0),
            "sigma": point["sign_sigma"],
        })

    run = {
        "size": size,
        "slurm_job": job,
        "partition": partition,
        "state": state,
        "role": role,
        "core_h_request": cpus * timelimit_h,
        "core_h_sacct": cpu_time_raw / 3600.0,
        "wall_s": wall_s,
        "timeline": {"submitted": submitted, "started": started, "ended": ended},
        "pending_reason": pending,
        "monitor_events": monitor_events,
        "obs": obs,
    }
    if state == "FAILED":
        run["failure"] = {"stage": role, "evidence": FAILURE_NOTES[job]}
    runs.append(run)

deviations = [
    {
        "cell": "tfim-chain--qmc", "rule": "R7",
        "what": "Context7 had no index entry for the selected Julia packages; used the official pinned documentation and source instead.",
        "why": "The mandated documentation path returned no relevant library, while exact package API evidence was required to implement the card's custom-model interface.",
        "evidence": "run.log:5",
    },
    {
        "cell": "tfim-chain--qmc", "rule": "R4",
        "what": "Replaced cumulative checkpoint chunks with independent Carlo MPI chains.",
        "why": "The installed Carlo 0.3.4 / StochasticSeriesExpansion 0.1.2 pair has an incompatible checkpoint-read method; independent chains are explicitly the card's SSE precision and parallelism route, so the algorithm was not substituted.",
        "evidence": "run.log:24",
    },
    {
        "cell": "tfim-chain--qmc", "rule": "R9",
        "what": "Shipped cell-prefixed scripts with direct rsync into the pinned remote checkout's scripts directory.",
        "why": "harness_slurm.sh supports submit/status/fetch but has no plain-script ship operation; writes were restricted to the R15 shipping contract.",
        "evidence": "run.log:7",
    },
    {
        "cell": "tfim-chain--qmc", "rule": "R14",
        "what": "Used direct read-only SSH for log tailing, sstat, detailed sacct CPUTimeRaw, and compute-node process inspection.",
        "why": "harness_slurm.sh status exposes queue state only and cannot supply the mandatory first-progress, stall, CPU-accumulation, or exact accounting evidence.",
        "evidence": "run.log:65",
    },
    {
        "cell": "tfim-chain--qmc", "rule": "R12",
        "what": "Used direct SSH for the required exact-path removal of the fetched remote cell run directory.",
        "why": "harness_slurm.sh has no cleanup operation; the target was validated and limited to this cell's billed run directory.",
        "evidence": "run.log:66",
    },
]

result = {
    "cell": "tfim-chain--qmc",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "SSE large-beta ground-state projection",
    "software": "StochasticSeriesExpansion.jl 0.1.2 on Carlo.jl 0.3.4",
    "status_runtime": "COMPLETED",
    "runs": runs,
    "core_hours_total": sum(run["core_h_sacct"] for run in runs),
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": False,
    "ladder_termination": {
        "last_size": 128,
        "last_core_h_sacct": 7.04,
        "next_size": 512,
        "projection_factor": 16.0,
        "next_projected_core_h": 112.64,
        "single_run_cap_core_h": 100.0,
        "evidence": "run.log:63",
    },
    "deviations": deviations,
    "artifacts": [
        "Project.toml", "Manifest.toml", "tfim_sse.jl", "extract_results.jl",
        "aggregate_results.py", "tfim-chain--qmc_run.sbatch", "smoke.env",
        "production_L8.env", "production_L32.env", "production_L128.env",
        "build_result.py", "plot_ladder.py", "run.log", "ladder.png",
        "choices.json", "worker-report.md",
    ],
}

(CELL_DIR / "result.json").write_text(json.dumps(result, indent=2) + "\n")
