#!/usr/bin/env python3
"""Assemble binding raw-evidence records from fetched manifests and Slurm logs."""

import json
import math
import pathlib
import re


cell_dir = pathlib.Path(__file__).resolve().parent
repo = cell_dir.parents[3]

runs = [
    {
        "run_id": "ising-2d-onsager--qcs-L2",
        "job": 10007892,
        "size": 2,
        "partition": "debug",
        "request": 1.0,
        "role": "normalization-diagnostic",
    },
    {
        "run_id": "ising-2d-onsager--qcs-L2-normfix",
        "job": 10007895,
        "size": 2,
        "partition": "debug",
        "request": 1.0,
        "role": "accepted-smoke",
    },
    {
        "run_id": "ising-2d-onsager--qcs-L3",
        "job": 10007897,
        "size": 3,
        "partition": "i64m512u",
        "request": 8.0,
        "role": "convergence-diagnostic",
    },
    {
        "run_id": "ising-2d-onsager--qcs-L3-refine",
        "job": 10007901,
        "size": 3,
        "partition": "i64m512u",
        "request": 16.0,
        "role": "accepted-rung",
    },
    {
        "run_id": "ising-2d-onsager--qcs-L4",
        "job": 10007908,
        "size": 4,
        "partition": "i64m512u",
        "request": 64.0,
        "role": "hard-wall-rung",
    },
]


def read_accounting(job):
    fields = (cell_dir / f"sacct-{job}.txt").read_text().strip().split("|")
    if len(fields) != 10:
        raise RuntimeError(f"unexpected sacct record for {job}: {fields}")
    return {
        "job": int(fields[0]),
        "state": fields[1],
        "exit_code": fields[2],
        "cpus": int(fields[3]),
        "elapsed_s": int(fields[4]),
        "cpu_s": int(fields[5]),
        "submitted": fields[6],
        "started": fields[7],
        "ended": fields[8],
        "max_rss": fields[9] or None,
    }


def read_events(run_id):
    path = cell_dir / f"monitor-{run_id}.jsonl"
    events = []
    for line in path.read_text().splitlines():
        event = json.loads(line)
        events.append(
            {
                key: event[key]
                for key in ("t", "event", "note")
                if key in event
            }
        )
    return events


oracle = -math.sqrt(2.0)
records = []
for item in runs:
    accounting = read_accounting(item["job"])
    manifest_path = repo / "results" / item["run_id"] / "manifest.json"
    obs = []
    diagnostics = {"max_rss": accounting["max_rss"]}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        value = float(manifest["best"]["internal_energy_per_site"])
        obs.append(
            {
                "name": "internal_energy_per_site",
                "value": value,
                "oracle": oracle,
                "rel_err": abs(value - oracle) / abs(oracle),
                "sigma": None,
            }
        )
        diagnostics.update(
            {
                "qubits": int(manifest["N"]),
                "best_depth": int(manifest["best"]["depth"]),
                "free_energy_per_site": float(manifest["best"]["free_energy_per_site"]),
                "entropy_per_site": float(manifest["best"]["entropy_per_site"]),
                "grad_norm": float(manifest["best"]["grad_norm"]),
                "last_depth_shift": manifest["last_depth_shift"],
                "deepest_seed_spread": manifest["deepest_seed_spread"],
                "gradient_check_abs_diff": manifest["gradient_check"]["abs_diff"],
                "finite_exact": manifest["finite_exact"],
                "compile_s": float(manifest["best"]["compile_s"]),
                "warm_value_grad_s": float(manifest["best"]["warm_value_grad_s"]),
                "optimizer_loop_s": float(manifest["best"]["optimizer_loop_s"]),
                "path_search_s": float(manifest["path_search_s"]),
            }
        )
    events = read_events(item["run_id"])
    if not manifest_path.exists():
        if accounting["state"] == "COMPLETED":
            raise RuntimeError(f"completed job {item['job']} has no fetched manifest")
        progress = [event["note"] for event in events if event.get("event") == "tail-progress"]
        if progress:
            match = re.search(
                r"depth=(\d+) seed=(\d+) iter=(\d+) "
                r"free_energy_per_site=([-+0-9.eE]+) "
                r"internal_energy_per_site=([-+0-9.eE]+) "
                r"entropy_per_site=([-+0-9.eE]+)",
                progress[-1],
            )
            if not match:
                raise RuntimeError(f"unparseable partial progress for {item['job']}")
            depth, seed, iteration, free_energy, value, entropy = match.groups()
            value = float(value)
            obs.append(
                {
                    "name": "internal_energy_per_site",
                    "value": value,
                    "oracle": oracle,
                    "rel_err": abs(value - oracle) / abs(oracle),
                    "sigma": None,
                }
            )
            diagnostics.update(
                {
                    "partial": True,
                    "depth": int(depth),
                    "seed": int(seed),
                    "optimizer_iteration": int(iteration),
                    "free_energy_per_site": float(free_energy),
                    "entropy_per_site": float(entropy),
                }
            )
    pending = None
    for line in (cell_dir / f"monitor-{item['run_id']}.jsonl").read_text().splitlines():
        event = json.loads(line)
        reason = event.get("pending_reason")
        if reason and reason != "None":
            pending = reason
            break

    record = {
        "size": item["size"],
        "slurm_job": item["job"],
        "partition": item["partition"],
        "state": accounting["state"],
        "role": item["role"],
        "core_h_request": item["request"],
        "core_h_sacct": accounting["cpu_s"] / 3600.0,
        "wall_s": accounting["elapsed_s"],
        "timeline": {
            "submitted": accounting["submitted"],
            "started": accounting["started"],
            "ended": accounting["ended"],
        },
        "pending_reason": pending,
        "monitor_events": events,
        "obs": obs,
        "diagnostics": diagnostics,
    }
    if accounting["state"] != "COMPLETED":
        record["failure"] = {
            "stage": "L=4 declared depth/seed convergence exceeded the per-run core-hour projection",
            "evidence": "run.log:120",
        }
    records.append(record)

total = sum(record["core_h_sacct"] for record in records)
largest = max(record["core_h_sacct"] for record in records)
deviations = json.loads((cell_dir / "deviations-cell.json").read_text())
cleanup = json.loads((cell_dir / "cleanup-evidence.json").read_text())

result = {
    "cell": "ising-2d-onsager--qcs",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "differentiable variational free-energy minimization with full-statevector forward simulation",
    "software": "TensorCircuit-NG 1.8.0 on JAX 0.10.2 CPU",
    "status_runtime": "FAILED",
    "failure": {
        "stage": "L=4 declared depth/seed convergence exceeded the per-run core-hour projection",
        "evidence": "run.log:120",
    },
    "unsuitable": None,
    "runs": records,
    "core_hours_total": total,
    "largest_single_run_core_h": largest,
    "fuse_tripped": total >= 200.0,
    "deviations": deviations,
    "remote_cleanup": cleanup,
    "hard_wall": {
        "slurm_job": 10007908,
        "size": 4,
        "depth_reached": 4,
        "optimizer_iteration_reached": 10,
        "measured_core_h_at_projection": 17.095277778,
        "declared_depth_work_factor": 7.0,
        "projected_core_h": 119.666944444,
        "cap_core_h": 100.0,
        "evidence": "run.log:120",
    },
    "artifacts": [
        "ising_qcs.py",
        "ising-2d-onsager--qcs-run.sh",
        "submit_rung.sh",
        "monitor_job.py",
        "collect_accounting.py",
        "cancel_budget_wall.py",
        "cleanup_remote.sh",
        "assemble_results.py",
        "audit_cell.py",
        "plot_ladder.py",
        "pyproject.toml",
        "uv.lock",
        "requirements.lock.txt",
        "deviations-cell.json",
        "cleanup-evidence.json",
        "run.log",
        "ladder.png",
        "ladder.pdf",
        "worker-report.md",
    ],
}

(cell_dir / "result.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({"status_runtime": result["status_runtime"], "core_hours_total": total}, sort_keys=True))
