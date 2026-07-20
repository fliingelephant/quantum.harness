#!/usr/bin/env python3
import json
from pathlib import Path


CELL = "hubbard-1d-lieb-wu--qmc"
ORACLE_THERMO = -0.5737293678984545
ORACLE_L6 = -0.6114510298121615
cell_dir = Path(__file__).resolve().parent
repo = cell_dir.parents[3]
jobs = json.loads((cell_dir / "jobs.json").read_text())
accounting = json.loads((cell_dir / "accounting.json").read_text())
ladder = json.loads((cell_dir / "ladder-data.json").read_text())
termination = json.loads((cell_dir / "termination.json").read_text())
deviations = json.loads((cell_dir / "deviations-cell.json").read_text())
fits = {int(row["L"]): row for row in ladder["sizes"]}


def read_events(job_id):
    path = cell_dir / f"monitor-{job_id}.jsonl"
    if not path.exists():
        return []
    events = []
    for line in path.read_text().splitlines():
        raw = json.loads(line)
        events.append({"t": raw["t"], "event": raw["event"], "note": raw["note"]})
    return events


def pending_reason(job_id):
    path = cell_dir / f"monitor-{job_id}.jsonl"
    if not path.exists():
        return None
    for line in path.read_text().splitlines():
        raw = json.loads(line)
        reason = raw.get("pending_reason")
        if reason not in (None, "None", "", "null"):
            return reason
    return None


runs = []
for job in jobs:
    jid = str(job["slurm_job"])
    acct = accounting[jid]
    run = {
        "size": job["size"],
        "slurm_job": job["slurm_job"],
        "partition": acct["partition"] or job["partition"],
        "state": acct["state"],
        "role": job["role"],
        "core_h_request": job["core_h_request"],
        "core_h_sacct": acct["cpu_time_raw_s"] / 3600.0,
        "wall_s": acct["elapsed_raw_s"],
        "timeline": {
            "submitted": acct["submitted"],
            "started": acct["started"],
            "ended": acct["ended"],
        },
        "pending_reason": pending_reason(jid),
        "monitor_events": read_events(jid),
        "obs": [],
    }
    if job.get("failure"):
        run["failure"] = job["failure"]
    if job.get("smoke_manifest"):
        manifest = json.loads((repo / job["smoke_manifest"]).read_text())
        variant = manifest["variants"]
        value = variant["e0_per_site"]
        run["obs"] = [{
            "name": "e0_per_site_finite_L6",
            "value": value,
            "oracle": ORACLE_L6,
            "rel_err": abs(value - ORACLE_L6) / abs(ORACLE_L6),
            "sigma": variant["sigma_per_site"],
        }]
        run["diagnostics"] = {
            "tau_int_blocks": variant["tau_int_blocks"],
            "drift_z": variant["drift_z"],
        }
    if job.get("accepted"):
        fit = fits[job["size"]]
        run["obs"] = [{
            "name": "e0_per_site",
            "value": fit["estimate"],
            "oracle": ORACLE_THERMO,
            "rel_err": fit["rel_err"],
            "sigma": fit["sigma"],
        }]
        run["diagnostics"] = fit["diagnostics"] | {"bias_fit": fit["fit"]}
    if job.get("diagnostic_manifest"):
        manifest = json.loads((repo / job["diagnostic_manifest"]).read_text())
        variants = manifest["variants"] if isinstance(manifest["variants"], list) else [manifest["variants"]]
        run["diagnostics"] = {
            "max_tau_int_blocks": max(row["tau_int_blocks"] for row in variants),
            "max_drift_z": max(row["drift_z"] for row in variants),
            "n_variants": len(variants),
            "convergence_remedy_applied_in_job": job.get("remedy_job"),
        }
    runs.append(run)

core_hours = sum(run["core_h_sacct"] for run in runs)
payload = {
    "cell": CELL,
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "ground-state constrained-path auxiliary-field QMC",
    "software": "official CPMC-Lab 2.0 with MATLAB R2023b Update 1",
    "status_runtime": termination["status_runtime"],
    "runs": runs,
    "core_hours_total": core_hours,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours >= 200.0,
    "termination": termination,
    "finite_size_fit": ladder.get("finite_size_fit"),
    "deviations": deviations,
    "artifacts": [
        "hubbard_cpmc_driver.m",
        "hubbard-1d-lieb-wu--qmc_run.sh",
        "submit_rung.sh",
        "monitor_job.py",
        "analyze_ladder.py",
        "plot_ladder.py",
        "ladder-data.json",
        "ladder.png",
        "ladder.pdf",
        "environment.json",
        "accounting.json",
        "run.log",
    ],
}
if termination["status_runtime"] == "FAILED":
    payload["failure"] = termination["failure"]
(cell_dir / "result.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(
    f"status={payload['status_runtime']} runs={len(runs)} core_hours={core_hours:.9f} "
    f"largest={payload['largest_single_run_core_h']:.9f}",
    flush=True,
)
