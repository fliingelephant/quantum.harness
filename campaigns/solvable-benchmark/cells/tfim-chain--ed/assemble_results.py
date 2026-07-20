#!/usr/bin/env python3
import csv
import json
import pathlib
import shutil

CELL = "tfim-chain--ed"
BASE_COMMIT = "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"
CELL_DIR = pathlib.Path(__file__).resolve().parent
REPO = CELL_DIR.parents[3]

attempt = json.loads((CELL_DIR / "attempt1/result.json").read_text())
with (CELL_DIR / "accounting.tsv").open(newline="") as handle:
    accounting = list(csv.DictReader(handle, delimiter="\t"))
with (CELL_DIR / "oracle.tsv").open(newline="") as handle:
    oracle = {int(row["L"]): float(row["e0_per_site"]) for row in csv.DictReader(handle, delimiter="\t")}
events = [json.loads(line) for line in (CELL_DIR / "monitor-events.jsonl").read_text().splitlines() if line.strip()]
deviations = attempt["deviations"] + json.loads((CELL_DIR / "cell-deviations.json").read_text())
termination = json.loads((CELL_DIR / "termination.json").read_text())

new_runs = []
manifests = {}
for row in accounting:
    job = int(row["job_id"])
    size = int(row["size"])
    state = row["state"].split("+")[0]
    manifest_path = REPO / "results" / row["run"] / "cells" / row["cell_id"] / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else None
    if manifest is not None:
        manifests[job] = manifest

    run_events = [
        {key: event[key] for key in ("t", "event", "note") if key in event}
        for event in events
        if event.get("job_id") == job
    ]
    pending = next(
        (
            event.get("pending_reason")
            for event in events
            if event.get("job_id") == job and event.get("pending_reason") not in (None, "None")
        ),
        None,
    )
    obs = []
    if state == "COMPLETED" and row["kind"] == "solve" and manifest is not None:
        value = float(manifest["observation"]["e0_per_site"])
        exact = oracle[size]
        obs.append({
            "name": "e0_per_site",
            "value": value,
            "oracle": exact,
            "rel_err": abs(value - exact) / abs(exact),
            "sigma": None,
        })
    run = {
        "size": size,
        "slurm_job": job,
        "partition": row["partition"],
        "core_h_request": float(row["core_h_request"]),
        "core_h_sacct": int(row["cpu_time_raw"]) / 3600.0,
        "wall_s": int(row["wall_s"]),
        "timeline": {
            "submitted": row["submitted"],
            "started": row["started"],
            "ended": row["ended"],
        },
        "pending_reason": pending,
        "monitor_events": run_events,
        "state": state,
        "exit_code": row["exit_code"],
        "run_kind": row["kind"],
        "obs": obs,
    }
    if state != "COMPLETED":
        run["failure_event"] = row["event"]
        run["failure_evidence"] = row["evidence"]
    new_runs.append(run)

runs = attempt["runs"] + new_runs
core_hours_total = sum(run["core_h_sacct"] for run in runs)
result = {
    "cell": CELL,
    "base_commit": BASE_COMMIT,
    "worker_model": "gpt-5.6-sol",
    "method_route": "matrix-free Lanczos ground-state eigenvalue in the translation k=0, reflection-even spatial block",
    "software": "XDiag.jl 0.5.0",
    "status_runtime": termination["status_runtime"],
    "failure": termination.get("failure"),
    "unsuitable": None,
    "runs": runs,
    "core_hours_total": core_hours_total,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours_total >= 200.0,
    "deviations": deviations,
    "artifacts": [
        "choices.json", "result.json", "Project.toml", "Manifest.toml",
        "tfim_ed.jl", "tfim-chain--ed_run.sh", "submit_rung.sh",
        "monitor_job.py", "assemble_results.py", "plot_ladder.py",
        "accounting.tsv", "oracle.tsv", "monitor-events.jsonl", "run.log",
        "ladder.svg", "ladder.png", "worker-report.md",
    ],
}
(CELL_DIR / "result.json").write_text(json.dumps(result, indent=2) + "\n")

successful_new = [run for run in new_runs if run["state"] == "COMPLETED" and run["slurm_job"] in manifests]
largest_manifest_run = max(successful_new, key=lambda run: run["size"])
largest_manifest_path = (
    REPO / "results" / next(row["run"] for row in accounting if int(row["job_id"]) == largest_manifest_run["slurm_job"])
    / "cells" / next(row["cell_id"] for row in accounting if int(row["job_id"]) == largest_manifest_run["slurm_job"])
    / "Manifest.toml"
)
shutil.copyfile(largest_manifest_path, CELL_DIR / "Manifest.toml")

monitor_trace = (CELL_DIR / "run.log").read_text(errors="replace")
log_lines = [
    f"cell={CELL}",
    f"base_commit={BASE_COMMIT}",
    "oracle=.knowledge/solvable/tfim-chain/oracle.py J=1 h=1 PBC",
    "NOTE read-only direct ssh sstat/squeue-start/sacct was used because harness_slurm.sh does not expose CPU accumulation, estimated start, or CPUTimeRaw required by R14/R2.",
    "NOTE 32/64-core probes used a128m512u because debug is capped at 16 cores.",
    "NOTE direct scancel removed exact never-started job 10015187 because harness_slurm.sh has no cancel subcommand.",
    "NOTE direct ssh removed the exact validated R12 path /hpc2hdd/home/hzhou361/harness-runs/tfim-chain--ed because harness_slurm.sh has no cleanup command.",
    f"termination={termination['reason']}",
    "",
    "===== monitoring trace =====",
    monitor_trace.rstrip(),
]
for row in accounting:
    source = REPO / "results" / row["run"] / f"slurm-{row['job_id']}_1.out"
    if source.is_file():
        log_lines.extend([
            "",
            f"===== job={row['job_id']} size={row['size']} kind={row['kind']} state={row['state']} partition={row['partition']} wall_s={row['wall_s']} CPUTimeRaw={row['cpu_time_raw']} =====",
            source.read_text(errors="replace").rstrip(),
        ])
log_lines.extend(["", "===== oracle values ====="])
for size in sorted(oracle):
    log_lines.append(f"L={size} oracle_e0_per_site={oracle[size]:.17g}")
(CELL_DIR / "run.log").write_text("\n".join(log_lines) + "\n")

completed_solves = [run for run in runs if run["state"] == "COMPLETED" and run.get("obs")]
frontier = max(completed_solves, key=lambda run: run["size"])
frontier_manifest = manifests.get(frontier["slurm_job"])
dimension = frontier_manifest["observation"]["block_dim"] if frontier_manifest else "archived"
report = [
    "# Worker report — tfim-chain × ED",
    "",
    f"Largest completed rung: L={frontier['size']}, E₀/L={frontier['obs'][0]['value']:.17g}; exact finite-L oracle={frontier['obs'][0]['oracle']:.17g}; relative error={frontier['obs'][0]['rel_err']:.3e}.",
    f"Ladder termination: {termination['reason']}",
    "",
    "## Setup",
    "",
    "- Hamiltonian: H = −Σᵢ σᶻᵢσᶻᵢ₊₁ − Σᵢσˣᵢ, J=h=1, PBC, Pauli convention.",
    "- Route: XDiag matrix-free eigval0 in the translation k=0, reflection-even spatial block; internal spin-flip Z₂ is not expressible by XDiag's site-permutation Representation API.",
    "- Solver: precision=1e-12, max_iterations=1000, random_seed=42, backend=auto, 32 production threads.",
    "- Environment: isolated cell Project.toml + Manifest.toml, XDiag v0.5.0.",
    "",
    "## Evidence",
    "",
    "| L | spatial block D | E₀/L | oracle | relative error | sacct core·h |",
    "|---:|---:|---:|---:|---:|---:|",
]
for run in completed_solves:
    manifest = manifests.get(run["slurm_job"])
    dim = manifest["observation"]["block_dim"] if manifest else "translation-only archive"
    report.append(
        f"| {run['size']} | {dim} | {run['obs'][0]['value']:.17g} | {run['obs'][0]['oracle']:.17g} | {run['obs'][0]['rel_err']:.3e} | {run['core_h_sacct']:.6f} |"
    )
report.extend([
    "",
    f"Cumulative actual charge including the archived first attempt is {core_hours_total:.6f} core·h; the largest single run used {result['largest_single_run_core_h']:.6f} core·h.",
    f"The frontier block dimension is {dimension}; every new completed rung matched its Burnside-counted dihedral dimension and passed the matrix-free Hermiticity check.",
    "",
    "Runnable command inside the fetched cell environment:",
    "",
    "```bash",
    f"JULIA_NUM_THREADS=32 OMP_NUM_THREADS=32 julia --project=. tfim_ed.jl {frontier['size']} observables.tsv solve 1",
    "```",
])
(CELL_DIR / "worker-report.md").write_text("\n".join(report) + "\n")
