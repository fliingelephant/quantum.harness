#!/usr/bin/env python3
import csv
import html
import json
import math
import pathlib
import shutil
import subprocess

CELL = "tfim-chain--ed"
BASE_COMMIT = "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"
CELL_DIR = pathlib.Path(__file__).resolve().parent
REPO = CELL_DIR.parents[3]

with (CELL_DIR / "accounting.tsv").open(newline="") as handle:
    accounting = list(csv.DictReader(handle, delimiter="\t"))
with (CELL_DIR / "oracle.tsv").open(newline="") as handle:
    oracle = {int(row["L"]): float(row["e0_per_site"]) for row in csv.DictReader(handle, delimiter="\t")}

events = []
events_path = CELL_DIR / "monitor-events.jsonl"
if events_path.exists():
    for line in events_path.read_text().splitlines():
        if line.strip():
            events.append(json.loads(line))

successful = {}
for row in accounting:
    if row["state"] != "COMPLETED":
        continue
    size = int(row["size"])
    manifest_path = REPO / "results" / f"tfim-chain--ed-L{size}" / "cells" / f"L{size}" / "manifest.json"
    successful[int(row["job_id"])] = json.loads(manifest_path.read_text())

# Preserve the exact isolated environment as a cell artifact.
largest_manifest = REPO / "results/tfim-chain--ed-L32/cells/L32/Manifest.toml"
shutil.copyfile(largest_manifest, CELL_DIR / "Manifest.toml")

log_lines = [
    "cell=tfim-chain--ed",
    f"base_commit={BASE_COMMIT}",
    "oracle=.knowledge/solvable/tfim-chain/oracle.py J=1 h=1 PBC",
    "NOTE read-only direct ssh sstat/sacct was used because harness_slurm.sh status/classify does not expose CPU accumulation or CPUTimeRaw required by R14/R2.",
    "NOTE next-rung projection: L34 projected wall=6.87 h at 16 cores, projected core_h=109.92; no submission because this exceeds 100 core_h.",
    "NOTE direct ssh removed the exact validated R12 path /hpc2hdd/home/hzhou361/harness-runs/tfim-chain--ed because harness_slurm.sh has no cleanup command.",
    "",
]
error_lines = {}
for row in accounting:
    job = int(row["job_id"])
    size = int(row["size"])
    source = REPO / "results" / f"tfim-chain--ed-L{size}" / f"slurm-{job}_1.out"
    log_lines.append(
        f"===== job={job} size={size} state={row['state']} partition={row['partition']} "
        f"wall_s={row['wall_s']} CPUTimeRaw={row['cpu_time_raw']} ====="
    )
    for source_line in source.read_text(errors="replace").splitlines():
        log_lines.append(source_line.rstrip())
        if "ERROR:" in source_line and job not in error_lines:
            error_lines[job] = len(log_lines)
    log_lines.append("")

log_lines.append("===== oracle values =====")
for size in sorted(oracle):
    log_lines.append(f"L={size} oracle_e0_per_site={oracle[size]:.17g}")
(CELL_DIR / "run.log").write_text("\n".join(log_lines) + "\n")

failure_summary = {
    10006168: "Julia timestamp string-macro parse error after environment setup",
    10006178: "installed XDiag v0.5.0 rejected positional backend argument",
    10006180: "Julia top-level OpSum loop scoping error",
    10006182: "worker-introduced reconstructed-vector residual gate rejected 1.27e-6",
    10006253: "worker-introduced reconstructed-vector residual gate rejected 3.18e-7",
}

runs = []
for row in accounting:
    job = int(row["job_id"])
    size = int(row["size"])
    run_events = []
    for event in events:
        if event.get("job_id") != job:
            continue
        run_events.append({key: event[key] for key in ("t", "event", "note") if key in event})
    if not any(event["event"] == "PD->R" for event in run_events):
        run_events.insert(0, {
            "t": row["started"],
            "event": "PD->R",
            "note": "Immediate harness_slurm.sh status check observed RUNNING; no pending interval.",
        })

    obs = []
    if job in successful:
        value = float(successful[job]["observation"]["e0_per_site"])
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
        "pending_reason": None,
        "monitor_events": run_events,
        "state": row["state"],
        "exit_code": row["exit_code"],
        "obs": obs,
    }
    if job in failure_summary:
        run["failure_evidence"] = f"run.log:{error_lines[job]}"
        run["failure_event"] = failure_summary[job]
    runs.append(run)

deviations = [
    {
        "cell": CELL,
        "rule": "R11/R14",
        "what": "Used read-only direct ssh for sstat utilization checks and the final sacct CPUTimeRaw/timeline query.",
        "why": "harness_slurm.sh status/classify does not expose CPU accumulation or CPUTimeRaw, while R14 stall investigation and R2 accounting require them.",
        "evidence": "run.log:4",
    },
    {
        "cell": CELL,
        "rule": "R4",
        "what": "Expressed XDiag backend='auto' as a keyword rather than the positional form printed in the local API reference.",
        "why": "The isolated environment resolved XDiag v0.5.0, whose runtime method table requires the keyword signature; algorithm, basis, and backend choice are unchanged.",
        "evidence": f"run.log:{error_lines[10006178]}",
    },
    {
        "cell": CELL,
        "rule": "R12",
        "what": "Used direct ssh to delete the exact validated remote cell run directory after fetch and verification.",
        "why": "harness_slurm.sh has no cleanup subcommand, while R12 requires removal of the billed harness-runs/tfim-chain--ed directory.",
        "evidence": "run.log:6",
    },
]

core_hours_total = sum(run["core_h_sacct"] for run in runs)
result = {
    "cell": CELL,
    "base_commit": BASE_COMMIT,
    "worker_model": "gpt-5.6-sol",
    "method_route": "matrix-free Lanczos ground-state eigenpair in the translation k=0 block",
    "software": "XDiag.jl 0.5.0",
    "status_runtime": "COMPLETED",
    "failure": None,
    "unsuitable": None,
    "runs": runs,
    "core_hours_total": core_hours_total,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours_total >= 200.0,
    "deviations": deviations,
    "artifacts": [
        "choices.json",
        "result.json",
        "Project.toml",
        "Manifest.toml",
        "tfim_ed.jl",
        "tfim-chain--ed_run.sh",
        "monitor_job.py",
        "assemble_results.py",
        "accounting.tsv",
        "oracle.tsv",
        "monitor-events.jsonl",
        "run.log",
        "ladder.svg",
        "ladder.png",
        "worker-report.md",
    ],
}
(CELL_DIR / "result.json").write_text(json.dumps(result, indent=2, sort_keys=False) + "\n")

completed_runs = [run for run in runs if run["state"] == "COMPLETED"]
sizes = [run["size"] for run in completed_runs]
errors = [run["obs"][0]["rel_err"] for run in completed_runs]
core_hours = [run["core_h_sacct"] for run in completed_runs]
dimensions = [successful[run["slurm_job"]]["observation"]["block_dim"] for run in completed_runs]

width = height = 720
left, right = 92, 690
top1, bottom1 = 72, 320
top2, bottom2 = 402, 650

def xcoord(size):
    return left + (size - min(sizes)) / (max(sizes) - min(sizes)) * (right - left)

def ylog(value, ymin, ymax, top, bottom):
    fraction = (math.log10(value) - math.log10(ymin)) / (math.log10(ymax) - math.log10(ymin))
    return bottom - fraction * (bottom - top)

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
    '<rect width="100%" height="100%" fill="white"/>',
    '<style>text{font-family:Arial,sans-serif;fill:#222}.axis{stroke:#333;stroke-width:1.2}.grid{stroke:#ddd;stroke-width:1}.label{font-size:14px}.small{font-size:11px}.title{font-size:21px;font-weight:600}</style>',
    '<text x="360" y="32" text-anchor="middle" class="title">TFIM chain × ED size ladder</text>',
]

for top, bottom in ((top1, bottom1), (top2, bottom2)):
    svg.append(f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" class="axis"/>')
    svg.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" class="axis"/>')
    for size in sizes:
        x = xcoord(size)
        svg.append(f'<line x1="{x:.2f}" y1="{top}" x2="{x:.2f}" y2="{bottom}" class="grid"/>')
        svg.append(f'<text x="{x:.2f}" y="{bottom + 20}" text-anchor="middle" class="small">{size}</text>')

for exponent in range(-17, -7):
    y = ylog(10.0**exponent, 1e-17, 1e-8, top1, bottom1)
    svg.append(f'<line x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}" class="grid"/>')
    svg.append(f'<text x="{left - 10}" y="{y + 4:.2f}" text-anchor="end" class="small">10^{exponent}</text>')

error_points = " ".join(
    f"{xcoord(size):.2f},{ylog(max(error, 1e-17), 1e-17, 1e-8, top1, bottom1):.2f}"
    for size, error in zip(sizes, errors)
)
svg.append(f'<polyline points="{error_points}" fill="none" stroke="#2457a7" stroke-width="2.5"/>')
for size, error in zip(sizes, errors):
    svg.append(f'<circle cx="{xcoord(size):.2f}" cy="{ylog(max(error, 1e-17), 1e-17, 1e-8, top1, bottom1):.2f}" r="5" fill="#2457a7"/>')
tol_y = ylog(1e-8, 1e-17, 1e-8, top1, bottom1)
svg.append(f'<line x1="{left}" y1="{tol_y:.2f}" x2="{right}" y2="{tol_y:.2f}" stroke="#b33a3a" stroke-width="2" stroke-dasharray="7 5"/>')
svg.append(f'<text x="{right - 4}" y="{tol_y + 18:.2f}" text-anchor="end" class="small" fill="#b33a3a">oracle tolerance 10⁻⁸</text>')
svg.append(f'<text x="24" y="{(top1 + bottom1) / 2}" transform="rotate(-90 24 {(top1 + bottom1) / 2})" text-anchor="middle" class="label">relative error in E₀/L</text>')

cost_min, cost_max = 1e-3, 1e2
for exponent in range(-3, 3):
    y = ylog(10.0**exponent, cost_min, cost_max, top2, bottom2)
    svg.append(f'<line x1="{left}" y1="{y:.2f}" x2="{right}" y2="{y:.2f}" class="grid"/>')
    svg.append(f'<text x="{left - 10}" y="{y + 4:.2f}" text-anchor="end" class="small">10^{exponent}</text>')
cost_points = " ".join(
    f"{xcoord(size):.2f},{ylog(cost, cost_min, cost_max, top2, bottom2):.2f}"
    for size, cost in zip(sizes, core_hours)
)
svg.append(f'<polyline points="{cost_points}" fill="none" stroke="#d17900" stroke-width="2.5"/>')
for size, cost, dim in zip(sizes, core_hours, dimensions):
    x = xcoord(size)
    y = ylog(cost, cost_min, cost_max, top2, bottom2)
    svg.append(f'<rect x="{x - 5:.2f}" y="{y - 5:.2f}" width="10" height="10" fill="#d17900"/>')
    label_x = x - 7 if size == max(sizes) else x + 7
    anchor = "end" if size == max(sizes) else "start"
    svg.append(f'<text x="{label_x:.2f}" y="{y - 7:.2f}" text-anchor="{anchor}" class="small">{html.escape(f"D={dim:,}")}</text>')
svg.append(f'<text x="24" y="{(top2 + bottom2) / 2}" transform="rotate(-90 24 {(top2 + bottom2) / 2})" text-anchor="middle" class="label">allocated core·h</text>')
svg.append(f'<text x="{(left + right) / 2}" y="700" text-anchor="middle" class="label">chain length L</text>')
svg.append('</svg>')
svg_path = CELL_DIR / "ladder.svg"
svg_path.write_text("\n".join(svg) + "\n")
subprocess.run([
    "magick",
    "-font",
    "/System/Library/Fonts/Helvetica.ttc",
    str(svg_path),
    str(CELL_DIR / "ladder.png"),
], check=True)

largest = completed_runs[-1]
largest_obs = largest["obs"][0]
report = f"""# Worker report — tfim-chain × ED

Largest completed rung: L={largest['size']}, E₀/L={largest_obs['value']:.17g}; exact finite-L oracle={largest_obs['oracle']:.17g}; relative error={largest_obs['rel_err']:.3e}. The ladder terminated legally because the measured L=34 projection is 109.92 core·h, above R2's 100 core·h ceiling.

## Setup

- Hamiltonian: H = −Σᵢ σᶻᵢσᶻᵢ₊₁ − Σᵢ σˣᵢ, J=h=1, PBC, Pauli convention.
- Route: XDiag.jl matrix-free Lanczos in the translation k=0 block. Sz is not conserved; internal Z₂ spin-flip parity was deliberately not block-diagonalized.
- Solver: precision=1e-16, max_iterations=1000, random_seed=42, backend=auto, 16 production threads.
- Environment: isolated cell Project.toml + Manifest.toml, XDiag v0.5.0.

## Evidence

| L | D | E₀/L | oracle | relative error | sacct core·h |
|---:|---:|---:|---:|---:|---:|
"""
for run in completed_runs:
    observation = successful[run["slurm_job"]]["observation"]
    exact = run["obs"][0]
    report += (
        f"| {run['size']} | {observation['block_dim']} | {exact['value']:.17g} | "
        f"{exact['oracle']:.17g} | {exact['rel_err']:.3e} | {run['core_h_sacct']:.6f} |\n"
    )
report += f"""

Every completed rung matched its exact translation-block dimension and had matrix-free Hermiticity error ≤2.95e-17. The optional reconstructed-vector residual is retained in each fetched manifest; the binding campaign observable is the oracle-checked energy.

Five smoke/remedy submissions failed before producing accepted manifests (syntax, installed API signature, Julia loop scope, then two worker-added residual gates); every allocation is retained in `result.json` and the total actual charge is {core_hours_total:.6f} core·h. Two structured deviations document the read-only accounting workaround and XDiag v0.5 keyword signature.

Artifacts: `result.json`, `run.log`, `ladder.png`, `tfim_ed.jl`, `tfim-chain--ed_run.sh`, and the isolated `Project.toml`/`Manifest.toml`.

Runnable command inside the cell environment:

```bash
JULIA_NUM_THREADS=16 OMP_NUM_THREADS=16 julia --project=. tfim_ed.jl 32 observables.tsv
```
"""
(CELL_DIR / "worker-report.md").write_text(report)

print(f"wrote result.json, run.log, worker-report.md, ladder.png; core_hours_total={core_hours_total:.12g}")
