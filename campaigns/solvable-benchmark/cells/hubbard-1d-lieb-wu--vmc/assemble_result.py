#!/usr/bin/env python3
"""Assemble raw campaign evidence from fetched manifests, monitoring, and sacct facts."""

import json
from pathlib import Path


cell_dir = Path(__file__).resolve().parent
accounting = json.loads((cell_dir / "accounting.json").read_text())
events = [
    json.loads(line)
    for line in (cell_dir / "monitor-events.jsonl").read_text().splitlines()
    if line.strip()
]
deviations = json.loads((cell_dir / "deviations-cell.json").read_text())
oracle = 0.0 - 0.5737293678984545


def monitor_events(job_id):
    return [
        {
            key: event[key]
            for key in ("t", "event", "note", "state", "pending_reason")
            if key in event
        }
        for event in events
        if event.get("job_id") == job_id
    ]


runs = []
for fact in accounting["jobs"]:
    job_events = monitor_events(fact["slurm_job"])
    pending = next(
        (
            event["pending_reason"]
            for event in job_events
            if event.get("pending_reason") not in (None, "None")
        ),
        None,
    )
    run = {
        "size": fact["size"],
        "run_kind": fact.get("run_kind", "ladder"),
        "slurm_job": fact["slurm_job"],
        "partition": fact["partition"],
        "state": fact["state"],
        "core_h_request": fact["core_h_request"],
        "core_h_sacct": fact["cpu_time_raw"] / 3600,
        "wall_s": fact["wall_s"],
        "timeline": fact["timeline"],
        "pending_reason": pending,
        "monitor_events": job_events,
        "obs": [],
    }
    if fact.get("manifest") and fact.get("run_kind") != "scaling_probe":
        manifest = json.loads((cell_dir / fact["manifest"]).read_text())
        aggregate = manifest["aggregate"]
        value = aggregate["energy_per_site"]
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
        if fact["size"] == 6:
            run["vmc"]["finite_L6_oracle"] = -0.6114510298121615
            run["vmc"]["finite_L6_rel_err"] = abs(
                value - run["vmc"]["finite_L6_oracle"]
            ) / abs(run["vmc"]["finite_L6_oracle"])
    if not fact.get("accepted"):
        run["failure"] = fact["failure"]
    runs.append(run)

artifacts = [
    "choices.json",
    "result.json",
    "worker-report.md",
    "run.log",
    "monitor-events.jsonl",
    "hubbard_vmc.py",
    "hubbard-1d-lieb-wu--vmc-run.sh",
    "submit_rung.sh",
    "monitor_job.py",
    "assemble_result.py",
    "plot_ladder.py",
    "hubbard-1d-lieb-wu--vmc-pyproject.toml",
    "pyproject.toml",
    "uv.lock",
    "requirements.txt",
    "settings.json",
    "settings-remedy.json",
    "settings-scaling.json",
    "extension-directive.md",
    "provenance.json",
    "accounting.json",
    "deviations-cell.json",
    "ladder.png",
    "ladder.pdf",
    "axes-L6.json",
    "axes-L12.json",
    "axes-L24.json",
    "axes-L24-remedy.json",
]
artifacts.extend(
    fact["manifest"]
    for fact in accounting["jobs"]
    if fact.get("manifest")
)

result = {
    "cell": "hubbard-1d-lieb-wu--vmc",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "Complex RBM neural quantum state VMC with MetropolisFermionHop sampling and SGD plus stochastic reconfiguration",
    "software": accounting["software"],
    "status_runtime": accounting["status_runtime"],
    "failure": accounting.get("failure"),
    "unsuitable": None,
    "runs": runs,
    "next_rung_projection": accounting.get("next_rung_projection"),
    "core_hours_total": sum(fact["cpu_time_raw"] for fact in accounting["jobs"]) / 3600,
    "largest_single_run_core_h": max(fact["cpu_time_raw"] for fact in accounting["jobs"]) / 3600,
    "fuse_tripped": sum(fact["cpu_time_raw"] for fact in accounting["jobs"]) / 3600 >= 200,
    "deviations": deviations,
    "artifacts": artifacts,
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
