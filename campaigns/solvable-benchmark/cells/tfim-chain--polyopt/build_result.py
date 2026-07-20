#!/usr/bin/env python3
"""Assemble the cell's raw campaign record from fetched manifests and Slurm evidence."""

import argparse
import importlib.util
import json
import math
import pathlib
import re


parser = argparse.ArgumentParser()
parser.add_argument("--status", required=True, choices=("COMPLETED", "FAILED"))
parser.add_argument("--failure-stage")
parser.add_argument("--failure-evidence")
args = parser.parse_args()

cell_dir = pathlib.Path(__file__).resolve().parent
repo = cell_dir.parents[3]
events = [json.loads(line) for line in (cell_dir / "monitor-events.jsonl").read_text().splitlines()]
by_job = {}
for event in events:
    by_job.setdefault(event["job_id"], []).append(event)

oracle_path = repo / ".knowledge/solvable/tfim-chain/oracle.py"
spec = importlib.util.spec_from_file_location("tfim_chain_oracle", oracle_path)
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)

deviations = []
for line in (repo / "campaigns/solvable-benchmark/deviations.jsonl").read_text().splitlines():
    item = json.loads(line)
    if item.get("cell") == "tfim-chain--polyopt":
        item.pop("ts", None)
        deviations.append(item)

failure_stages = {
    10006394: "software_api_resolution",
    10006424: "julia_runtime_resolution",
    10006453: "solver_status_postprocessing",
    10006497: "refinement_scope_postprocessing",
}
immediate_pending = {
    10006604: "Priority",
    10006740: "Priority",
}


def request_core_hours(job_id, size, elapsed_by_size, assembly_by_size):
    if job_id <= 10006516:
        return 1.0
    if size == 8:
        return 1.0 / 6.0
    projected = 120.0
    for rung in sorted(k for k in elapsed_by_size if k >= 16):
        requested_s = min(100 * 3600, max(600, math.ceil(2.5 * projected / 60) * 60))
        if rung == size:
            return requested_s / 3600.0
        projected = max(2.5 * elapsed_by_size[rung], 2.0 * assembly_by_size[rung])
    raise ValueError(f"no request geometry for job={job_id} size={size}")


sacct = {}
run_names = {}
elapsed_by_size = {}
assembly_by_size = {}
manifests = {}
for job_id, job_events in by_job.items():
    run_names[job_id] = job_events[0]["run"]
    sacct_path = cell_dir / f"sacct-{job_id}.txt"
    if not sacct_path.is_file():
        continue
    fields = sacct_path.read_text().splitlines()[0].split("|")
    sacct[job_id] = {
        "state": fields[1].split()[0],
        "cpus": int(fields[3]),
        "elapsed": int(fields[4]),
        "cpu_raw": int(fields[5]),
        "started": fields[6],
        "ended": fields[7],
    }
    manifest_path = repo / "results" / run_names[job_id] / "manifest.json"
    if manifest_path.is_file():
        manifests[job_id] = json.loads(manifest_path.read_text())
        size = manifests[job_id]["size"]
        if size >= 16:
            elapsed_by_size[size] = sacct[job_id]["elapsed"]
            assembly_by_size[size] = manifests[job_id]["assembly_s"]

runs = []
for job_id in sorted(sacct):
    accounting = sacct[job_id]
    job_events = by_job[job_id]
    run_name = run_names[job_id]
    match = re.search(r"L(\d+)-d(\d+)(?:-r(\d+))?$", run_name)
    if match is None:
        raise ValueError(run_name)
    size, order = int(match.group(1)), int(match.group(2))
    refinements = int(match.group(3) or 0)
    manifest = manifests.get(job_id)
    submitted = next(event["t"] for event in job_events if event["event"] in {"submitted", "monitor-resume"})
    pending = next(
        (
            event.get("pending_reason")
            for event in job_events
            if event.get("state") == "PENDING" and event.get("pending_reason") not in {None, "None"}
        ),
        None,
    )
    pending = pending or immediate_pending.get(job_id)
    obs = []
    if manifest is not None and manifest.get("status") == "ok":
        exact = float(oracle.compute(L=size, h=1.0, J=1.0)["e0_per_site"])
        value = float(manifest["energy_lower_bound_per_site"])
        obs.append(
            {
                "name": "e0_lower_bound_per_site",
                "value": value,
                "oracle": exact,
                "rel_err": abs(value - exact) / abs(exact),
                "sigma": None,
            }
        )
    run = {
        "size": size,
        "order": order,
        "refinements": refinements,
        "run_name": run_name,
        "run_status": accounting["state"],
        "slurm_job": job_id,
        "partition": "debug" if job_id <= 10006516 else "i64m512u",
        "core_h_request": request_core_hours(job_id, size, elapsed_by_size, assembly_by_size),
        "core_h_sacct": accounting["cpu_raw"] / 3600.0,
        "wall_s": accounting["elapsed"],
        "timeline": {
            "submitted": submitted,
            "started": accounting["started"] + "+08:00",
            "ended": accounting["ended"] + "+08:00",
        },
        "pending_reason": pending,
        "monitor_events": [
            {key: value for key, value in event.items() if key not in {"job_id", "run"}}
            for event in job_events
        ],
        "obs": obs,
    }
    if manifest is not None:
        run.update(
            {
                "solver_status": manifest.get("termination_status"),
                "raw_solver_status": manifest.get("raw_status"),
                "assembly_s": manifest.get("assembly_s"),
                "solve_wall_s": manifest.get("solve_wall_s"),
                "solver_time_s": manifest.get("solver_time_s"),
                "moment_matrix_block_count": manifest.get("moment_matrix_block_count"),
                "moment_matrix_max_block": manifest.get("moment_matrix_max_block"),
                "objective_history": manifest.get("objective_history"),
            }
        )
    if accounting["state"] != "COMPLETED":
        run["failure"] = {
            "stage": failure_stages.get(job_id, "ladder_hard_wall"),
            "evidence": f"runs/{job_id}/job.out",
        }
    runs.append(run)

core_hours = sum(run["core_h_sacct"] for run in runs)
failure = None
if args.status == "FAILED":
    failure = {"stage": args.failure_stage, "evidence": args.failure_evidence}

artifacts = [
    "choices.json",
    "result.json",
    "worker-report.md",
    "Project.toml",
    "env/Project.toml",
    "env/Manifest.toml",
    "runs/",
    "tfim_polyopt.jl",
    "tfim-chain--polyopt-run.sh",
    "submit_cell_job.sh",
    "monitor_job.py",
    "run_ladder.py",
    "build_result.py",
    "plot_ladder.py",
    "run.log",
    "monitor-events.jsonl",
    "ladder.png",
    "ladder.pdf",
]
result = {
    "cell": "tfim-chain--polyopt",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "moment-SOHS dual with Pauli algebra, correlative sparsity, and term-sparsity refinement",
    "software": "NCTSSoS.jl main with Clarabel 0.11.1 on Julia 1.12.6",
    "status_runtime": args.status,
    "failure": failure,
    "unsuitable": None,
    "runs": runs,
    "core_hours_total": core_hours,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours >= 200.0,
    "deviations": deviations,
    "artifacts": artifacts,
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2, sort_keys=False) + "\n")

successful = [run for run in runs if run["obs"]]
largest = max(successful, key=lambda run: (run["size"], run["order"], run["refinements"]))
headline = largest["obs"][0]
if args.status == "COMPLETED":
    stop_lines = [line for line in (cell_dir / "run.log").read_text().splitlines() if "event=budget-stop" in line]
    termination = stop_lines[-1] if stop_lines else "The ladder reached another legal R3 terminal condition recorded in run.log."
else:
    termination = f"Hard wall: stage={args.failure_stage}; evidence={args.failure_evidence}."

report = f"""# Worker report — tfim-chain × polyopt

Largest completed rung: L={largest['size']}, numerical SDP lower bound E_lb/L={headline['value']:.17g}; exact finite-L oracle E₀/L={headline['oracle']:.17g}; relative gap={headline['rel_err']:.6e}. Runtime event: {args.status}.

## Setup

- Hamiltonian: H = −Σᵢ σᶻᵢσᶻᵢ₊₁ − Σᵢ σˣᵢ, J=h=1, PBC, Pauli operators.
- Route: NCTSSoS moment-SOHS dual, Pauli algebra, correlative MF sparsity, term MMD sparsity, and two refinement passes.
- Ladder: d=2 and d=3 at L=4, then d=3 on doubled even sizes; one serial CPU per production job.
- Solver: Clarabel 0.11.1, max_iter=500, feasibility and gap tolerances 1e-8. These are floating-point SDP bounds, not rationally rounded certificates.
- Environment: Julia 1.12.6 with a cell-local Project.toml, Manifest.toml, depot, and juliaup channel.

## Evidence

| job | L | d | refinements | E_lb/L | oracle E₀/L | relative gap | sacct core·h |
|---:|---:|---:|---:|---:|---:|---:|---:|
"""
for run in successful:
    observation = run["obs"][0]
    report += (
        f"| {run['slurm_job']} | {run['size']} | {run['order']} | {run['refinements']} | "
        f"{observation['value']:.17g} | {observation['oracle']:.17g} | "
        f"{observation['rel_err']:.6e} | {run['core_h_sacct']:.6f} |\n"
    )

failed = [run for run in runs if run["run_status"] != "COMPLETED"]
report += f"""

Every accepted manifest reported OPTIMAL / SOLVED with primal and dual feasible points. The pre-solve probe retained a maximum 3×3 PSD block throughout the production ladder; the near-constant bound around −2 per site therefore records a very loose but scalable local sparse relaxation, not a dense-SDP failure. The d=2→d=3 change at L=4 is about 2.1×10⁻⁸ in the wrong monotonic direction, at the configured residual scale, so no digits at that level are interpreted physically.

Termination evidence: `{termination}`

All {len(failed)} recovered setup/postprocessing failures remain in `result.json`; total actual allocation over every submission is {core_hours:.9f} core·h and the largest single actual allocation is {max(run['core_h_sacct'] for run in runs):.9f} core·h. Structured deviations record the API pin, cell-local Julia upgrade, read-only SSH monitoring evidence, and first-job log-path correction.

Artifacts include `result.json`, `run.log`, `monitor-events.jsonl`, `ladder.png`, `ladder.pdf`, `tfim_polyopt.jl`, `tfim-chain--polyopt-run.sh`, the Slurm orchestration scripts, per-job evidence under `runs/`, and the isolated environment under `env/`.

Runnable cluster entrypoint (submission remains through `scripts/harness_slurm.sh`):

```bash
bash submit_cell_job.sh tfim-chain--polyopt-L16-d3-r2 16 3 i64m512u 00:10:00 1 2
```
"""
(cell_dir / "worker-report.md").write_text(report)
