#!/usr/bin/env python3
"""Assemble binding raw-evidence result.json from fetched manifests and sacct."""

import json
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
CELL_DIR = Path(__file__).resolve().parent
FETCHED = ROOT / "results" / "ising-2d-onsager--qmc"
ORACLE = -math.sqrt(2.0)

RUNS = [
    {"job": 10006890, "size": 4, "role": "environment-diagnostic", "request": 1.0},
    {"job": 10006924, "size": 4, "role": "accepted-smoke", "request": 1.0},
    {"job": 10006928, "size": 16, "role": "accepted-rung", "request": 96.0},
    {"job": 10006931, "size": 64, "role": "accepted-rung", "request": 96.0},
    {"job": 10006939, "size": 256, "role": "accepted-rung", "request": 96.0},
    {"job": 10007129, "size": 256, "role": "accepted-rung-refinement", "request": 96.0},
]

accounting = json.loads((CELL_DIR / "accounting.json").read_text())
runs = []
for spec in RUNS:
    job = spec["job"]
    acct = accounting[str(job)]
    events_path = CELL_DIR / f"monitor-{job}.jsonl"
    events = [json.loads(line) for line in events_path.read_text().splitlines() if line]
    pending_reason = None
    for event in events:
        if event["event"] == "queue-check" and "state=PENDING" in event["note"]:
            pending_reason = event["note"].split("reason=", 1)[1]

    obs = []
    diagnostics = {}
    manifest_path = FETCHED / "jobs" / str(job) / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        point = manifest["observations"][-1]
        obs.extend([
            {
                "name": "internal_energy_per_site",
                "value": point["energy_per_site"],
                "oracle": ORACLE,
                "rel_err": abs(point["energy_per_site"] - ORACLE) / abs(ORACLE),
                "sigma": point["energy_sigma"],
            },
            {
                "name": "average_sign",
                "value": point["average_sign"],
                "oracle": 1.0,
                "rel_err": abs(point["average_sign"] - 1.0),
                "sigma": point["sign_sigma"],
            },
        ])
        raw = json.loads((FETCHED / "jobs" / str(job) / "ising_qmc.results.json").read_text())[0]
        energy = raw["results"]["Energy"]
        log_text = (FETCHED / f"slurm-{job}.out").read_text(errors="replace")
        chain_ids = set(re.findall(r"run(\d+)", log_text))
        diagnostics = {
            "energy_autocorr_bins": energy["autocorr_time"],
            "internal_bin_sweeps": int(energy["internal_bin_len"]),
            "rebin_count": int(energy["rebin_count"]),
            "rebin_len": int(energy["rebin_len"]),
            "acceptance": point["acceptance"],
            "abs_magnetization": point["abs_magnetization"],
            "mpi_ranks": acct["req_cpus"],
            "independent_chains": len(chain_ids),
        }

    run = {
        "size": spec["size"],
        "slurm_job": job,
        "partition": acct["partition"],
        "state": acct["state"],
        "role": spec["role"],
        "core_h_request": spec["request"],
        "core_h_sacct": acct["cpu_time_raw"] / 3600.0,
        "wall_s": acct["wall_s"],
        "timeline": {
            "submitted": acct["submitted"],
            "started": acct["started"],
            "ended": acct["ended"],
        },
        "pending_reason": pending_reason,
        "monitor_events": events,
        "obs": obs,
    }
    if diagnostics:
        run["diagnostics"] = diagnostics
    if acct["state"] != "COMPLETED":
        run["failure"] = {
            "stage": "MPI launch environment",
            "evidence": "run.log:9",
        }
    runs.append(run)

accepted = [run for run in runs if run["role"].startswith("accepted")]
largest = accepted[-1]
scale_factor = 256.0
next_projected = largest["core_h_sacct"] * scale_factor
deviations = [
    {
        "cell": "ising-2d-onsager--qmc",
        "rule": "R4",
        "what": "Used the selected tool card's canonical non-SSE Carlo.jl Metropolis implementation for the classical Ising Boltzmann ensemble.",
        "why": "The method card assigns the QMC class but lists quantum SSE/fermion/DMC routes; the target oracle is explicitly classical, and the tool card supplies the exact periodic 2D Ising AbstractMC code shape without changing the model.",
        "evidence": "skills/using-sse/references/sse-api.md:461",
    },
    {
        "cell": "ising-2d-onsager--qmc",
        "rule": "R7",
        "what": "Context7 had no index entry for StochasticSeriesExpansion.jl or Carlo.jl; used the selected skill's pinned local API reference.",
        "why": "Both mandated library resolutions returned unrelated packages, while the local reference includes the canonical Ising implementation and exact installed API shape.",
        "evidence": "run.log:5",
    },
    {
        "cell": "ising-2d-onsager--qmc",
        "rule": "R9",
        "what": "Shipped only cell-prefixed files with direct rsync into the pinned remote checkout's scripts directory.",
        "why": "harness_slurm.sh has no plain-script ship operation; submission/status/fetch still used the required wrapper, and shared-checkout writes stayed within the R15 contract.",
        "evidence": "run.log:7",
    },
    {
        "cell": "ising-2d-onsager--qmc",
        "rule": "R14",
        "what": "Used direct read-only SSH for live MPI-process checks and exact sacct CPUTimeRaw accounting.",
        "why": "The wrapper exposes queue state and fetch but not sstat, compute-node process rows, or CPUTimeRaw; those fields are mandatory for stall diagnosis and R2 accounting.",
        "evidence": "run.log:12",
    },
    {
        "cell": "ising-2d-onsager--qmc",
        "rule": "R12",
        "what": "Used direct SSH for exact-path deletion of the fetched remote cell run directory.",
        "why": "harness_slurm.sh has no cleanup operation; the deletion target was validated and restricted to this cell's billed run directory.",
        "evidence": "run.log:22",
    },
]

result = {
    "cell": "ising-2d-onsager--qmc",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "finite-temperature sign-free local-update QMC (single-spin Metropolis)",
    "software": "Carlo.jl 0.3.4 from the StochasticSeriesExpansion.jl/Carlo.jl stack",
    "status_runtime": "COMPLETED",
    "runs": runs,
    "core_hours_total": sum(run["core_h_sacct"] for run in runs),
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": sum(run["core_h_sacct"] for run in runs) >= 200.0,
    "ladder_termination": {
        "last_size": largest["size"],
        "last_core_h_sacct": largest["core_h_sacct"],
        "next_size": largest["size"] * 4,
        "projection_factor": scale_factor,
        "next_projected_core_h": next_projected,
        "single_run_cap_core_h": 100.0,
        "evidence": "run.log:20",
    },
    "deviations": deviations,
    "artifacts": [
        "Project.toml", "Manifest.toml", "ising_qmc.jl", "extract_results.jl",
        "ising-2d-onsager--qmc_run.sbatch", "submit_rung.sh", "monitor_job.py",
        "collect_accounting.py", "assemble_results.py", "plot_ladder.py",
        "smoke.env", "production_L16.env", "production_L64.env",
        "production_L256.env", "accounting.json", "choices.json", "run.log",
        "production_L256_refine.env",
        "monitor-10006890.jsonl", "monitor-10006924.jsonl",
        "monitor-10006928.jsonl", "monitor-10006931.jsonl",
        "monitor-10006939.jsonl", "monitor-10007129.jsonl",
        "deviations-cell.json", "worker-report.md", "ladder.png",
    ],
}

(CELL_DIR / "result.json").write_text(json.dumps(result, indent=2) + "\n")
