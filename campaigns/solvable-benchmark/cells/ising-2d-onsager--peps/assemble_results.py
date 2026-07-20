#!/usr/bin/env python3
import datetime as dt
import json
import pathlib
import shutil
import subprocess
from zoneinfo import ZoneInfo


CELL_DIR = pathlib.Path(__file__).resolve().parent
REPO = CELL_DIR.parents[3]
BASE_COMMIT = "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"


def cluster_time_to_utc(value):
    if not value or value == "Unknown":
        return None
    local = dt.datetime.fromisoformat(value).replace(tzinfo=ZoneInfo("Asia/Hong_Kong"))
    return local.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def load_events(job):
    path = CELL_DIR / f"monitor-{job}.jsonl"
    return [
        {"t": item["t"], "event": item["event"], "note": item["note"]}
        for item in (json.loads(line) for line in path.read_text().splitlines() if line.strip())
    ]


submissions = []
for path in sorted(CELL_DIR.glob("submission-*.json")):
    item = json.loads(path.read_text())
    item["path"] = path
    submissions.append(item)
job_ids = ",".join(str(item["slurm_job"]) for item in submissions)
accounting = subprocess.check_output(
    [
        "ssh",
        "hpc2",
        "bash -lc '/opt/slurm/bin/sacct -X -j "
        + job_ids
        + " -n -P --format=JobIDRaw,State,ExitCode,CPUTimeRaw,ElapsedRaw,Start,End,AllocCPUS,MaxRSS'",
    ],
    text=True,
)
(CELL_DIR / "sacct.txt").write_text(accounting)
sacct = {}
for line in accounting.splitlines():
    if not line.strip():
        continue
    job, state, exit_code, cpu_raw, elapsed, started, ended, alloc_cpus, max_rss = line.split("|")[:9]
    sacct[int(job)] = {
        "state": state,
        "exit_code": exit_code,
        "cpu_time_raw": int(cpu_raw),
        "elapsed_s": int(elapsed),
        "started": cluster_time_to_utc(started),
        "ended": cluster_time_to_utc(ended),
        "alloc_cpus": int(alloc_cpus),
        "max_rss": max_rss or None,
    }

attempt1 = json.loads((CELL_DIR / "result-attempt1.json").read_text())
runs = attempt1["runs"]
redo_manifests = {}
for item in submissions:
    attempt = item.get("attempt")
    if attempt not in {
        "energy-diagnosis",
        "redo",
        "redo-warmstart",
        "redo-cancelled",
        "warmstart-smoke",
    }:
        continue
    job = item["slurm_job"]
    raw = sacct[job]
    hours, minutes, seconds = (int(part) for part in item["walltime_request"].split(":"))
    run = {
        "size": item["size"],
        "slurm_job": job,
        "partition": item["partition"],
        "state": raw["state"],
        "exit_code": raw["exit_code"],
        "core_h_request": item["cpus"] * (3600 * hours + 60 * minutes + seconds) / 3600,
        "core_h_sacct": raw["cpu_time_raw"] / 3600,
        "wall_s": raw["elapsed_s"],
        "timeline": {
            "submitted": item["submitted"],
            "started": raw["started"],
            "ended": raw["ended"],
        },
        "pending_reason": (CELL_DIR / f"pending-{job}.txt").read_text().strip() or None,
        "monitor_events": load_events(job),
        "obs": [],
        "attempt": attempt,
    }
    result_dir = REPO / "results" / item["run_id"]
    source_log = result_dir / f"slurm-{job}.out"
    shutil.copy2(source_log, CELL_DIR / source_log.name)
    if attempt == "energy-diagnosis":
        diagnosis = json.loads((result_dir / "diagnosis.json").read_text())
        shutil.copy2(result_dir / "diagnosis.json", CELL_DIR / "energy-diagnosis.json")
        run["purpose"] = item["purpose"]
        run["finite_network_checks"] = diagnosis["results"]
        for check in diagnosis["results"]:
            suffix = f"T{check['T']:.15g}_L{check['L']}"
            run["obs"].append(
                {
                    "name": f"validated_energy_insertion_{suffix}",
                    "value": check["validated_u"],
                    "oracle": check["direct_u"],
                    "rel_err": abs(check["validated_u"] - check["direct_u"]) / abs(check["direct_u"]),
                    "sigma": None,
                }
            )
    elif attempt == "redo-cancelled":
        run["failure"] = {
            "stage": "initialization-remedy-cancel",
            "evidence": f"slurm-{job}.out",
        }
    else:
        output_dir = result_dir / "cells/cell-0001"
        manifest = json.loads((output_dir / "manifest.json").read_text())
        chi = item["size"]
        artifact_stem = (
            f"warmstart-smoke-chi{chi}"
            if attempt == "warmstart-smoke"
            else f"redo-chi{chi}"
        )
        if attempt in {"redo", "redo-warmstart"}:
            redo_manifests[chi] = manifest
        shutil.copy2(output_dir / "manifest.json", CELL_DIR / f"manifest-{artifact_stem}.json")
        shutil.copy2(output_dir / "observables.tsv", CELL_DIR / f"observables-{artifact_stem}.tsv")
        shutil.copy2(output_dir / "ctmrg.log", CELL_DIR / f"ctmrg-{artifact_stem}.log")
        shutil.copy2(output_dir / "Project.toml", CELL_DIR / "Project.toml")
        shutil.copy2(output_dir / "Manifest.toml", CELL_DIR / "Manifest.toml")
        run["ctmrg_grid"] = [
            {
                "T": obs["T"],
                "converged": obs["converged"],
                "residual": obs["ctmrg_residual"],
                "iterations": obs["ctmrg_iterations"],
                "truncation_error": obs["truncation_error"],
                "point_wall_s": obs["wall_s"],
            }
            for obs in manifest["observations"]
        ]
        for obs in manifest["observations"]:
            suffix = format(obs["T"], ".15g")
            run["obs"].extend(
                [
                    {
                        "name": f"internal_energy_per_site_T{suffix}",
                        "value": obs["internal_energy_per_site"],
                        "oracle": obs["oracle_internal_energy"],
                        "rel_err": obs["internal_energy_rel_err"],
                        "sigma": None,
                    },
                    {
                        "name": f"free_energy_per_site_T{suffix}",
                        "value": obs["free_energy"],
                        "oracle": obs["oracle_free_energy"],
                        "rel_err": obs["free_energy_rel_err"],
                        "sigma": None,
                    },
                    {
                        "name": f"magnetization_abs_T{suffix}",
                        "value": obs["magnetization_abs"],
                        "oracle": obs["oracle_magnetization"],
                        "rel_err": obs["magnetization_rel_err"],
                        "sigma": None,
                    },
                ]
            )
        run["tiny_network_max_rel_err"] = max(
            obs["tiny_tensor_rel_err"] for obs in manifest["observations"]
        )
        run["tiny_energy_max_abs_err"] = max(
            obs["tiny_energy_abs_err"] for obs in manifest["observations"]
        )
        run["all_residual_converged"] = manifest["all_residual_converged"]
    runs.append(run)

redo_runs = sorted(
    (run for run in runs if run.get("attempt") in {"redo", "redo-warmstart"}),
    key=lambda run: run["size"],
)
latest_run = redo_runs[-1]
latest_size = latest_run["size"]
next_size = 2 * latest_size
projected_next_core_h = latest_run["core_h_sacct"] * (next_size / latest_size) ** 3
if projected_next_core_h <= 100:
    raise SystemExit(
        f"ladder incomplete: projected chi={next_size} cost {projected_next_core_h:.6g} core-h is within R2"
    )

core_hours_total = sum(run["core_h_sacct"] for run in runs)
result = {
    "cell": "ising-2d-onsager--peps",
    "base_commit": BASE_COMMIT,
    "worker_model": "gpt-5.6-sol",
    "method_route": "fixed-tensor single-layer CTMRG contraction of the infinite classical Ising partition function",
    "software": "PEPSKit.jl 0.7.0; TensorKit.jl 0.15.3",
    "status_runtime": "COMPLETED",
    "runs": runs,
    "core_hours_total": core_hours_total,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours_total >= 200,
    "ladder_termination": {
        "last_size": latest_size,
        "next_size": next_size,
        "reason": "projected-core-hour-cap",
        "scaling_model": "CTMRG wall proportional to chi_env^3 at fixed grid and iteration cap",
        "measured_last_core_h_sacct": latest_run["core_h_sacct"],
        "projected_next_core_h": projected_next_core_h,
        "per_run_core_h_cap": 100,
        "evidence": "sacct.txt",
    },
    "deviations": json.loads((CELL_DIR / "deviations-cell.json").read_text()),
    "artifacts": sorted(path.name for path in CELL_DIR.iterdir() if path.is_file()),
}
(CELL_DIR / "result.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")

latest_manifest = redo_manifests[latest_size]
at_t2 = next(obs for obs in latest_manifest["observations"] if obs["T"] == 2.0)
capped = [obs for obs in latest_manifest["observations"] if not obs["converged"]]
diagnosis = json.loads((CELL_DIR / "energy-diagnosis.json").read_text())
report = f"""# ising-2d-onsager × PEPS worker report

Runtime state: `COMPLETED`. Fixed-tensor PEPSKit CTMRG represented H = −Σ⟨ij⟩sᵢsⱼ with J = 1 as an infinite 1×1 square-lattice partition-function network and completed the corrected χ_env = {', '.join(map(str, sorted(redo_manifests)))} ladder.

At χ_env = {latest_size}, T = 2, u = {at_t2['internal_energy_per_site']:.15g} versus Onsager {at_t2['oracle_internal_energy']:.15g} (relative error {at_t2['internal_energy_rel_err']:.6g}); f − T∂Tf independently gives {at_t2['thermo_internal_energy_per_site']:.15g} (relative error {at_t2['thermo_internal_energy_rel_err']:.6g}). Free-energy and |m| relative errors are {at_t2['free_energy_rel_err']:.6g} and {at_t2['magnetization_rel_err']:.6g}.

The rejected documented E factor misses direct 2×2/3×3 enumeration by up to {max(row['documented_abs_err'] for row in diagnosis['results']):.6g}; the corrected basis-aware insertion agrees to {max(row['validated_abs_err'] for row in diagnosis['results']):.6g}. The largest per-grid 2×2 insertion error is {max(obs['tiny_energy_abs_err'] for manifest in redo_manifests.values() for obs in manifest['observations']):.6g}.

Residual-capped points ({len(capped)} at χ_env = {latest_size}) are retained separately from observable convergence, as required by the audit. The next χ_env = {next_size} rung projects to {projected_next_core_h:.6g} core·h, above the 100 core·h run cap; the cell stops legally after {core_hours_total:.6g} cumulative core·h.

Re-run a corrected rung with `campaigns/solvable-benchmark/cells/ising-2d-onsager--peps/submit_rung.sh <chi_env> <partition> <HH:MM:SS> <cpus>`. Rebuild records with `python3 campaigns/solvable-benchmark/cells/ising-2d-onsager--peps/assemble_results.py`, then render the figure with `uv run --with matplotlib python campaigns/solvable-benchmark/cells/ising-2d-onsager--peps/plot_ladder.py`.
"""
(CELL_DIR / "worker-report.md").write_text(report)
