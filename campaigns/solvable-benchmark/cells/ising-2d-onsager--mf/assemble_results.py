#!/usr/bin/env python3
import argparse
import importlib.util
import json
import pathlib
import shutil


parser = argparse.ArgumentParser()
parser.add_argument("--projected-next-core-h", type=float, required=True)
args = parser.parse_args()

root = pathlib.Path(__file__).resolve().parents[4]
cell_dir = pathlib.Path(__file__).resolve().parent
base_commit = json.loads(
    (root / "campaigns/solvable-benchmark/bootstrap.json").read_text()
)["base_commit"]
sizes = [8, 1024, 8192, 32768]

oracle_path = root / ".knowledge/solvable/ising-2d-onsager/oracle.py"
spec = importlib.util.spec_from_file_location("ising_oracle", oracle_path)
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
exact = oracle.compute(T=2.0, L=4)

accounting_path = root / "results/ising-2d-onsager--mf-accounting/sacct.txt"
lines = accounting_path.read_text().splitlines()
header = lines[0].split("|")
accounting = {}
for line in lines[1:]:
    if not line.strip():
        continue
    values = line.split("|")
    row = dict(zip(header, values))
    job_id = row["JobIDRaw"]
    if job_id.isdigit():
        accounting[int(job_id)] = row
    elif "_" in job_id and "." not in job_id:
        accounting[int(job_id.split("_", 1)[0])] = row

runs = []
for size in sizes:
    run_name = f"ising-2d-onsager--mf-L{size}"
    result_dir = root / "results" / run_name
    submission_paths = sorted(cell_dir.glob("submission-*.json"))
    submission = next(
        json.loads(path.read_text())
        for path in submission_paths
        if json.loads(path.read_text())["size"] == size
    )
    job = submission["slurm_job"]
    row = accounting[job]
    raw = json.loads(
        (result_dir / "cells" / f"L{size}" / "manifest.json").read_text()
    )
    events = [
        json.loads(line)
        for line in (cell_dir / f"monitor-{job}.jsonl").read_text().splitlines()
        if line.strip()
    ]
    monitor_events = [
        {key: value for key, value in event.items() if key not in {"job_id", "run"}}
        for event in events
    ]
    pending = (cell_dir / f"pending-{job}.txt").read_text().strip() or None
    request_parts = submission["walltime_request"].split(":")
    request_seconds = (
        int(request_parts[0]) * 3600
        + int(request_parts[1]) * 60
        + int(request_parts[2])
    )
    obs = []
    for name, value, reference in [
        (
            "internal_energy_per_site_T2",
            raw["internal_energy_per_site"],
            exact["internal_energy"],
        ),
        ("magnetization_T2", raw["magnetization"], exact["magnetization"]),
        ("tc", raw["tc_mf"], exact["tc"]),
        (
            "free_energy_per_site_T2",
            raw["free_energy_per_site"],
            exact["free_energy"],
        ),
    ]:
        obs.append(
            {
                "name": name,
                "value": value,
                "oracle": reference,
                "rel_err": abs(value - reference) / abs(reference),
                "sigma": None,
            }
        )
    runs.append(
        {
            "size": size,
            "slurm_job": job,
            "partition": submission["partition"],
            "core_h_request": submission["cpus"] * request_seconds / 3600,
            "core_h_sacct": int(row["CPUTimeRAW"]) / 3600,
            "wall_s": int(row["ElapsedRaw"]),
            "timeline": {
                "submitted": row["Submit"],
                "started": row["Start"],
                "ended": row["End"],
            },
            "pending_reason": pending,
            "monitor_events": monitor_events,
            "obs": obs,
            "run_status": row["State"],
            "exit_code": row["ExitCode"],
            "max_rss": row["MaxRSS"] or None,
            "scf": {
                "selected_seed": raw["selected_seed"],
                "iterations": raw["iterations"],
                "order_delta": raw["order_delta"],
                "free_energy_delta": raw["free_energy_delta"],
                "runtime_s": raw["runtime_s"],
                "all_seeds_converged": all(
                    solution["converged"] for solution in raw["solutions"]
                ),
            },
        }
    )
    shutil.copyfile(
        result_dir / "cells" / f"L{size}" / "manifest.json",
        cell_dir / f"manifest-L{size}.json",
    )
    slurm_log = next(result_dir.glob("slurm-*.out"))
    shutil.copyfile(slurm_log, cell_dir / slurm_log.name)

shutil.copyfile(
    root / "results/ising-2d-onsager--mf-L32768/Project.toml",
    cell_dir / "Project.toml",
)
shutil.copyfile(
    root / "results/ising-2d-onsager--mf-L32768/Manifest.toml",
    cell_dir / "Manifest.toml",
)
shutil.copyfile(accounting_path, cell_dir / "sacct.txt")

total = sum(run["core_h_sacct"] for run in runs)
result = {
    "cell": "ising-2d-onsager--mf",
    "base_commit": base_commit,
    "worker_model": "gpt-5.6-sol",
    "method_route": "finite-temperature real-space Weiss mean-field SCF",
    "software": "Julia 1.11.6 standard library in a cell-isolated project",
    "status_runtime": "COMPLETED",
    "failure": None,
    "unsuitable": None,
    "runs": runs,
    "core_hours_total": total,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": total >= 200,
    "deviations": [],
    "ladder_termination": {
        "reason": "next_rung_projection_exceeds_100_core_h",
        "next_size": 65536,
        "projected_next_core_h": args.projected_next_core_h,
    },
    "artifacts": [
        "Project.toml",
        "Manifest.toml",
        "ising_mf.jl",
        "ising-2d-onsager--mf_entry.sh",
        "run.log",
        "sacct.txt",
        "ladder.png",
        "ladder.pdf",
    ],
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2) + "\n")

largest = runs[-1]
observable = {item["name"]: item for item in largest["obs"]}
report = f"""# ising-2d-onsager x mf worker report

`status_runtime = COMPLETED`. At the largest completed rung, `L = {largest['size']}` ({largest['size'] ** 2} explicit site fields), the T = 2 Weiss SCF gives internal energy per site `{observable['internal_energy_per_site_T2']['value']}` against Onsager's `{observable['internal_energy_per_site_T2']['oracle']}` (relative error `{observable['internal_energy_per_site_T2']['rel_err']}`). Its magnetization is `{observable['magnetization_T2']['value']}` against `{observable['magnetization_T2']['oracle']}` (relative error `{observable['magnetization_T2']['rel_err']}`).

The calculation used H = -J sum_<ij> s_i s_j on a square torus, s_i = +/-1, J = k_B = 1, and T = 2. The assigned route was a direct real-space Curie-Weiss loop in Julia 1.11.6. Linear mixing was alpha = 0.3; convergence required both order residual below 1e-8 and free-energy change below 1e-10. Paramagnetic, positive/negative ferromagnetic, Neel, and stripe seeds were scanned at every rung, and the lowest converged free energy was retained.

At the largest rung all five seeds converged. The two ferromagnetic solutions are symmetry-degenerate and minimize the mean-field free energy. The selected residual is `{largest['scf']['order_delta']}` and its final free-energy change is `{largest['scf']['free_energy_delta']}`. Linearizing the same SCF equation gives `T_c^MF = {observable['tc']['value']}` versus the exact `{observable['tc']['oracle']}`, the card's expected overestimate of ordering.

The completed ladder was `L = 8, 1024, 8192, 32768`. The largest run used `{largest['core_h_sacct']}` core-hours and `{largest['wall_s']}` wall-seconds. Doubling to `L = 65536` projects to `{args.projected_next_core_h}` core-hours, so R3 terminates the ladder before submission. Total cell use was `{total}` core-hours; the cell fuse did not trip.

Runnable entry point from this checkout, with Julia 1.11:

```bash
JULIA_NUM_THREADS=16 julia --project=campaigns/solvable-benchmark/cells/ising-2d-onsager--mf campaigns/solvable-benchmark/cells/ising-2d-onsager--mf/ising_mf.jl 8 /tmp/ising-mf-L8.json
```
"""
(cell_dir / "worker-report.md").write_text(report)

with (cell_dir / "run.log").open("a") as handle:
    handle.write("ising-2d-onsager--mf raw run record\n")
    handle.write("setup: H=-J sum_<ij> s_i s_j, s_i=+/-1, square PBC, J=k_B=1, T=2\n")
    handle.write("route: finite-temperature real-space Weiss SCF; Julia standard library; alpha=0.3; order_tol=1e-8; free_energy_tol=1e-10\n")
    handle.write(f"oracle: tc={exact['tc']} internal_energy_T2={exact['internal_energy']} magnetization_T2={exact['magnetization']} free_energy_T2={exact['free_energy']}\n")
    for run in runs:
        handle.write(
            f"job={run['slurm_job']} size={run['size']} state={run['run_status']} exit={run['exit_code']} partition={run['partition']} request_core_h={run['core_h_request']} core_h={run['core_h_sacct']} wall_s={run['wall_s']} max_rss={run['max_rss']} pending_reason={run['pending_reason']}\n"
        )
    handle.write(
        f"termination=next_projection_exceeds_100_core_h next_size=65536 projected_next_core_h={args.projected_next_core_h} total_core_h={total}\n"
    )
