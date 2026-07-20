#!/usr/bin/env python3
"""Assemble the QCS cell's raw manifests, monitoring, and Slurm accounting."""

import json
import pathlib


CELL = pathlib.Path(__file__).resolve().parent
REPO = CELL.parents[3]
BASE_COMMIT = "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"
ORACLES = {
    4: -1.3065629648763768,
    8: -1.2814577238707532,
    12: -1.2768829292567314,
    16: -1.275287154672291,
    20: -1.2745494843182374,
}
RUNS = [
    ("tfim-chain--qcs-L4", 10006633, 4, "debug", 1.0, "smoke"),
    ("tfim-chain--qcs-L4-refine", 10006637, 4, "debug", 1.0, "depth-refinement"),
    ("tfim-chain--qcs-L8", 10006643, 8, "i64m512u", 4.0, "ladder"),
    ("tfim-chain--qcs-L12", 10006661, 12, "i64m512u", 8.0, "ladder"),
    ("tfim-chain--qcs-L12-refine", 10006673, 12, "i64m512u", 8.0, "depth-refinement"),
    ("tfim-chain--qcs-L16", 10006694, 16, "i64m512u", 48.0, "ladder"),
    ("tfim-chain--qcs-L16-refine", 10006774, 16, "i64m512u", 48.0, "depth-refinement"),
    ("tfim-chain--qcs-L16-optresume", 10006946, 16, "i64m512u", 48.0, "optimizer-refinement"),
    ("tfim-chain--qcs-L20", 10007178, 20, "i64m512u", 96.0, "ladder"),
]


def iso_cluster(value):
    return value + "+08:00" if value and "+" not in value and not value.endswith("Z") else value


def read_events(run):
    path = CELL / f"monitor-{run}.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def read_sacct(job):
    path = CELL / f"sacct-{job}.txt"
    fields = path.read_text().strip().split("|")
    if len(fields) < 9:
        raise RuntimeError(f"malformed {path}")
    return {
        "state": fields[1],
        "exit_code": fields[2],
        "cpus": int(fields[3]),
        "elapsed": int(fields[4]),
        "cpu_time": int(fields[5]),
        "started": iso_cluster(fields[6]),
        "ended": iso_cluster(fields[7]),
    }


def submitted_time(events):
    note = next(event["note"] for event in events if event["event"] == "submitted")
    return note.removeprefix("submitted_at=")


runs = []
for run, job, size, partition, requested, role in RUNS:
    events = read_events(run)
    sacct = read_sacct(job)
    pending = next(
        (event.get("pending_reason") for event in events if event.get("state") == "PENDING"),
        None,
    )
    entry = {
        "size": size,
        "run_id": run,
        "role": role,
        "slurm_job": job,
        "partition": partition,
        "state": sacct["state"],
        "exit_code": sacct["exit_code"],
        "core_h_request": requested,
        "core_h_sacct": sacct["cpu_time"] / 3600.0,
        "wall_s": sacct["elapsed"],
        "timeline": {
            "submitted": submitted_time(events),
            "started": sacct["started"],
            "ended": sacct["ended"],
        },
        "pending_reason": pending,
        "monitor_events": [
            {"t": event["t"], "event": event["event"], "note": event["note"]}
            for event in events
        ],
        "obs": [],
    }
    manifest_path = REPO / "results" / run / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        energy = float(manifest["best"]["energy_per_site"])
        oracle = ORACLES[size]
        entry["obs"] = [{
            "name": "e0_per_site",
            "value": energy,
            "oracle": oracle,
            "rel_err": abs(energy - oracle) / abs(oracle),
            "sigma": None,
        }]
        entry["qcs_evidence"] = {
            "depth": int(manifest["best"]["depth"]),
            "seed": int(manifest["best"]["seed"]),
            "grad_norm": float(manifest["best"]["grad_norm"]),
            "optimizer_success": bool(manifest["best"]["optimizer_success"]),
            "deepest_seed_spread": float(manifest["deepest_seed_spread"]),
            "last_depth_shift": None if manifest["last_depth_shift"] is None else float(manifest["last_depth_shift"]),
            "gradient_check_abs_err": float(manifest["gradient_check"]["abs_diff"]),
            "pauli_mvp_abs_err": (
                None
                if manifest["pauli_mvp_check"] is None
                else float(manifest["pauli_mvp_check"]["abs_diff"])
            ),
            "compile_s": float(manifest["best"]["compile_s"]),
            "warm_value_grad_s": float(manifest["best"]["warm_value_grad_s"]),
            "optimizer_loop_s": float(manifest["best"]["optimizer_loop_s"]),
        }
    runs.append(entry)

final = runs[-1]
status = "COMPLETED" if final["state"] == "COMPLETED" and final["obs"] else "FAILED"
result = {
    "cell": "tfim-chain--qcs",
    "base_commit": BASE_COMMIT,
    "worker_model": "gpt-5.6-sol",
    "method_route": "VQE-like differentiable energy minimization with a translation-invariant Hamiltonian variational circuit and exact full-statevector contraction",
    "software": "TensorCircuit-NG 1.8.0 + JAX 0.10.2 (CPU, complex128)",
    "status_runtime": status,
    "runs": runs,
    "core_hours_total": sum(run["core_h_sacct"] for run in runs),
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": sum(run["core_h_sacct"] for run in runs) >= 200.0,
    "deviations": [],
    "artifacts": [
        "tfim_qcs.py",
        "tfim-chain--qcs-run.sh",
        "submit_rung.sh",
        "monitor_job.py",
        "assemble_results.py",
        "plot_ladder.py",
        "pyproject.toml",
        "uv.lock",
        "requirements.lock.txt",
        "run.log",
        "ladder.png",
    ],
}
if status == "FAILED":
    result["failure"] = {
        "stage": "L=20 ladder rung",
        "evidence": f"sacct-{final['slurm_job']}.txt:1",
    }

(CELL / "result.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({
    "status_runtime": status,
    "runs": len(runs),
    "core_hours_total": result["core_hours_total"],
    "largest_single_run_core_h": result["largest_single_run_core_h"],
}, sort_keys=True))
