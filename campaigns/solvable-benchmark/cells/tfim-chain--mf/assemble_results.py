#!/usr/bin/env python3
import json
import math
import pathlib
import re
import shutil
import subprocess


CELL = "tfim-chain--mf"
ROOT = pathlib.Path(__file__).resolve().parents[4]
CELL_DIR = pathlib.Path(__file__).resolve().parent
FETCH_DIR = ROOT / "results" / CELL
JOBS = [
    {"size": 8, "job": 10006388, "partition": "debug", "cores": 4, "request_s": 300, "success": False, "monitor": "monitor-L8.jsonl"},
    {"size": 8, "job": 10006397, "partition": "debug", "cores": 4, "request_s": 300, "success": True, "monitor": "monitor-L8-retry.jsonl"},
    {"size": 1048576, "job": 10006400, "partition": "i64m512u", "cores": 16, "request_s": 600, "success": True, "monitor": "monitor-L1048576.jsonl"},
    {"size": 67108864, "job": 10006403, "partition": "i64m512u", "cores": 16, "request_s": 2700, "success": True, "monitor": "monitor-L67108864.jsonl"},
    {"size": 1073741824, "job": 10006470, "partition": "i64m512u", "cores": 16, "request_s": 21600, "success": True, "monitor": "monitor-L1073741824.jsonl"},
]


def sacct(job):
    command = [
        "ssh", "-o", "BatchMode=yes", "hpc2",
        f"/opt/slurm/bin/sacct -j {job} --format=JobIDRaw,State,ExitCode,AllocCPUS,CPUTimeRaw,ElapsedRaw,Submit,Start,End,MaxRSS -n -P",
    ]
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=True)
    rows = [line.split("|") for line in completed.stdout.splitlines() if line.strip()]
    parent = next(row for row in rows if row[0] == str(job))
    batch = next(row for row in rows if row[0] == f"{job}.batch")
    return {
        "state": parent[1],
        "exit_code": parent[2],
        "alloc_cpus": int(parent[3]),
        "cpu_time_raw": int(parent[4]),
        "elapsed_raw": int(parent[5]),
        "submitted": parent[6] + "+08:00",
        "started": parent[7] + "+08:00",
        "ended": parent[8] + "+08:00",
        "max_rss": batch[9],
    }


def critical_oracle(L):
    # At J=h=1, the ORACLE.md finite-size dispersion sum reduces exactly to
    # e0(L) = -2 csc(pi/(2L))/L.  This avoids allocating the oracle.py O(L)
    # momentum array at the billion-site rung.
    return -2.0 / (L * math.sin(math.pi / (2.0 * L)))


runs = []
log_lines = [
    "tfim-chain--mf raw run record",
    "setup: H=-sum sigma_z(i)sigma_z(i+1)-sum sigma_x(i), Pauli, PBC, J=h=1",
    "route: zero-temperature real-space Weiss SCF; Julia standard library; alpha=0.3; order_tol=1e-8; energy_tol=1e-10",
    "oracle: local oracle.py --help and L=8,1048576,67108864 executed; critical finite-L closed form used for all machine records",
    "precheck: hpc2 reachable; debug and i64m512u live-probed; remote PINNED_COMMIT=e9fea1c13a3ea1fc841b20691f5003fbecfec7ea+47dd02d",
]

for job in JOBS:
    scheduler = sacct(job["job"])
    expected_state = "COMPLETED" if job["success"] else "FAILED"
    if scheduler["state"] != expected_state:
        raise SystemExit(f"job {job['job']} state {scheduler['state']} != {expected_state}")
    events = [json.loads(line) for line in (CELL_DIR / job["monitor"]).read_text().splitlines() if line.strip()]
    pending_reason = None
    for event in events:
        match = re.search(r"state=PENDING reason=([^ ]+)", event["note"])
        if match:
            pending_reason = match.group(1)
            break

    output_name = f"slurm-{job['job']}_1.out"
    shutil.copy2(FETCH_DIR / output_name, CELL_DIR / output_name)
    run = {
        "size": job["size"],
        "slurm_job": job["job"],
        "partition": job["partition"],
        "core_h_request": job["cores"] * job["request_s"] / 3600.0,
        "core_h_sacct": scheduler["cpu_time_raw"] / 3600.0,
        "wall_s": scheduler["elapsed_raw"],
        "timeline": {
            "submitted": scheduler["submitted"],
            "started": scheduler["started"],
            "ended": scheduler["ended"],
        },
        "pending_reason": pending_reason,
        "monitor_events": events,
        "obs": [],
        "run_status": scheduler["state"],
        "exit_code": scheduler["exit_code"],
        "max_rss": scheduler["max_rss"],
    }
    if job["success"]:
        raw_path = FETCH_DIR / "raw" / f"L{job['size']}.json"
        raw = json.loads(raw_path.read_text())
        shutil.copy2(raw_path, CELL_DIR / f"raw-L{job['size']}.json")
        oracle = critical_oracle(job["size"])
        run["obs"] = [{
            "name": "e0_per_site",
            "value": raw["e0_per_site"],
            "oracle": oracle,
            "rel_err": abs((raw["e0_per_site"] - oracle) / oracle),
            "sigma": None,
        }]
        run["scf"] = {
            "selected_seed": raw["selected_seed"],
            "iterations": raw["iterations"],
            "order_delta": raw["order_delta"],
            "energy_delta": raw["energy_delta"],
            "mean_abs_mz": raw["mean_abs_mz"],
            "runtime_s": raw["runtime_s"],
            "all_seeds_converged": all(solution["converged"] for solution in raw["solutions"]),
        }
    else:
        run["failure"] = {
            "stage": "result serialization after completed SCF",
            "evidence": f"{output_name}:40",
        }
    runs.append(run)
    log_lines.append(
        f"job={job['job']} size={job['size']} state={scheduler['state']} exit={scheduler['exit_code']} "
        f"partition={job['partition']} request_core_h={job['cores'] * job['request_s'] / 3600.0:.9g} "
        f"cpu_time_raw={scheduler['cpu_time_raw']} core_h={scheduler['cpu_time_raw'] / 3600.0:.12g} "
        f"wall_s={scheduler['elapsed_raw']} max_rss={scheduler['max_rss']} pending_reason={pending_reason}"
    )

successful = [run for run in runs if run["run_status"] == "COMPLETED"]
last = successful[-1]
previous = successful[-2]
next_size = 2 * last["size"]
projected_next_core_h = last["core_h_sacct"] * (next_size / last["size"])
if projected_next_core_h <= 100.0:
    raise SystemExit(f"R3 requires another rung: next projection {projected_next_core_h} core-hours")

deviation = {
    "cell": CELL,
    "rule": "R14",
    "what": "Retried the L=8 smoke rung once after SCF completed but Julia failed while lowering the JSON timestamp-format expression",
    "why": "The failure was confined to result serialization; the timestamp formatter was moved to a top-level constant and the full method-identical smoke run was repeated",
    "evidence": "slurm-10006388_1.out:40",
}
core_hours = sum(run["core_h_sacct"] for run in runs)
artifacts = [
    "choices.json", "result.json", "worker-report.md", "run.log", "tfim_mf.jl",
    "tfim-chain--mf_entry.sh", "monitor_job.py", "assemble_results.py", "plot_ladder.py",
    "Project.toml", "Manifest.toml", "ladder.png", "ladder.pdf",
] + [f"slurm-{job['job']}_1.out" for job in JOBS] + [job["monitor"] for job in JOBS]
artifacts += [f"raw-L{job['size']}.json" for job in JOBS if job["success"]]

result = {
    "cell": CELL,
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "zero-temperature real-space Weiss mean-field SCF",
    "software": "Julia 1.11.6 standard library in a cell-isolated project",
    "status_runtime": "COMPLETED",
    "failure": None,
    "unsuitable": None,
    "runs": runs,
    "core_hours_total": core_hours,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours >= 200.0,
    "ladder_termination": {
        "reason": "next_rung_projection_exceeds_single_run_budget",
        "next_size": next_size,
        "projected_next_core_h": projected_next_core_h,
        "projection_basis_size": last["size"],
        "projection_scaling": "O(L)",
    },
    "deviations": [deviation],
    "artifacts": artifacts,
}

shutil.copy2(FETCH_DIR / "Project.toml", CELL_DIR / "Project.toml")
shutil.copy2(FETCH_DIR / "Manifest.toml", CELL_DIR / "Manifest.toml")
(CELL_DIR / "result.json").write_text(json.dumps(result, indent=2) + "\n")
log_lines.append(
    f"termination=next_projection_exceeds_100_core_h next_size={next_size} "
    f"projected_next_core_h={projected_next_core_h:.12g} total_core_h={core_hours:.12g}"
)
log_lines.append("deviation=R14 retry evidence=slurm-10006388_1.out:40")
cleanup = subprocess.run(
    ["ssh", "-o", "BatchMode=yes", "hpc2", "test ! -e /hpc2hdd/home/hzhou361/harness-runs/tfim-chain--mf"],
    cwd=ROOT,
    text=True,
    capture_output=True,
)
log_lines.append(
    "remote_cleanup=confirmed path=/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--mf"
    if cleanup.returncode == 0
    else "remote_cleanup=pending path=/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--mf"
)
(CELL_DIR / "run.log").write_text("\n".join(log_lines) + "\n")
