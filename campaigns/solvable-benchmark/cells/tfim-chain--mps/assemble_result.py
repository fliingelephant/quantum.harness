#!/usr/bin/env python3
import csv
import json
from pathlib import Path


cell_dir = Path(__file__).resolve().parent
spec = json.loads((cell_dir / "run-specs.json").read_text())

with (cell_dir / "raw" / "sacct.tsv").open(newline="") as stream:
    accounting = {
        row["JobIDRaw"]: row
        for row in csv.DictReader(stream, delimiter="|")
        if row["JobIDRaw"]
    }

runs = []
for attempt in spec["runs"]:
    job = str(attempt["slurm_job"])
    row = accounting[job]
    rung_path = cell_dir / "raw" / attempt["raw_dir"] / "rung.json"
    rung = json.loads(rung_path.read_text()) if rung_path.exists() else None
    obs = []
    diagnostics = {
        "slurm_state": row["State"],
        "exit_code": row["ExitCode"],
    }
    if rung is not None:
        obs.append({
            "name": "e0_per_site",
            "value": rung["e0_per_site"],
            "oracle": rung["oracle"],
            "rel_err": rung["rel_err"],
            "sigma": None,
        })
        diagnostics.update({
            "bnorm": rung["bnorm"],
            "reported_error": rung["reported_error"],
            "converged": rung["converged"],
            "iterations": rung["iterations"],
            "wall_s_physics": rung["wall_s_physics"],
            "julia_threads": rung["julia_threads"],
            "blas_threads": rung["blas_threads"],
        })
    runs.append({
        "size": attempt["size"],
        "attempt": attempt["attempt"],
        "attempt_status": row["State"],
        "slurm_job": attempt["slurm_job"],
        "partition": row["Partition"],
        "core_h_request": attempt["core_h_request"],
        "core_h_sacct": int(row["CPUTimeRAW"]) / 3600,
        "wall_s": int(row["ElapsedRaw"]),
        "timeline": {
            "submitted": row["Submit"] + "+08:00",
            "started": row["Start"] + "+08:00",
            "ended": row["End"] + "+08:00",
        },
        "pending_reason": attempt["pending_reason"],
        "monitor_events": attempt["monitor_events"],
        "obs": obs,
        "diagnostics": diagnostics,
    })

core_hours = sum(run["core_h_sacct"] for run in runs)
successful = [run for run in runs if run["attempt_status"] == "COMPLETED" and run["obs"]]
last = max(successful, key=lambda run: run["size"])
next_projection = 8 * last["core_h_sacct"]

result = {
    "cell": "tfim-chain--mps",
    "base_commit": spec["base_commit"],
    "worker_model": spec["worker_model"],
    "method_route": "VUMPS infinite uniform MPS",
    "software": spec["software"],
    "status_runtime": spec["status_runtime"],
    "failure": spec["failure"],
    "unsuitable": None,
    "runs": runs,
    "ladder_termination": {
        "reason": spec["ladder_termination_reason"],
        "largest_completed_size": last["size"],
        "next_size": 2 * last["size"],
        "projected_core_h": next_projection,
        "projection_basis": "8 * largest completed rung CPUTimeRaw (D-cubed scaling)",
    },
    "core_hours_total": core_hours,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours >= 200,
    "deviations": spec["deviations"],
    "artifacts": spec["artifacts"],
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2) + "\n")

lines = [
    "tfim-chain--mps raw run log",
    f"base_commit={spec['base_commit']}",
    "hamiltonian=H=-J sum sigma_z(i)sigma_z(i+1)-h sum sigma_x(i); J=1; h=1; Pauli; infinite chain",
    "oracle_command=cd .knowledge/solvable && uv run python tfim-chain/oracle.py --L 16 --h 1.0",
    "oracle_L16_e0_per_site=-1.275287154672291",
    "oracle_e0_thermodynamic=-1.2732395447351628",
    "oracle_gap_single_fermion=0.0",
    "oracle_mx=0.636619772331759",
    "precheck=hpc2 SSH OK; debug and i64m512u available",
    "docs=MPSKit had no Context7 corpus; used the selected using-mpskit card's checked-in API reference and the pinned installed package source",
    "support job=10007335 purpose=intermediate-accounting partition=debug pending_reason=QOSMaxCpuPerUserLimit terminal=completed",
    "support job=10007399 purpose=retry-diagnostic partition=i64m512u first_status=not-in-queue terminal=completed",
    "support job=10008925 purpose=final-accounting partition=i64m512u pending_reason=Nodes-required-DOWN-DRAINED-or-reserved terminal=completed",
    "support job=10008952 purpose=final-accounting-copy partition=debug first_status=not-in-queue terminal=completed",
    "support job=10008955 purpose=remote-cleanup partition=debug first_status=not-in-queue terminal=completed",
    "support job=10008985 purpose=remote-cleanup-confirmation partition=debug first_status=not-in-queue terminal=completed",
]
for run in runs:
    observation = run["obs"][0] if run["obs"] else None
    lines.append(
        "run "
        f"D={run['size']} attempt={run['attempt']} job={run['slurm_job']} "
        f"state={run['attempt_status']} elapsed_s={run['wall_s']} "
        f"cpu_time_raw_s={run['core_h_sacct'] * 3600:g} "
        f"e0={observation['value'] if observation else 'null'} "
        f"oracle={observation['oracle'] if observation else 'null'} "
        f"rel_err={observation['rel_err'] if observation else 'null'}"
    )
    for event in run["monitor_events"]:
        lines.append(
            f"monitor job={run['slurm_job']} t={event['t']} event={event['event']} note={event['note']}"
        )
lines.extend([
    f"core_hours_total={core_hours}",
    f"largest_single_run_core_h={result['largest_single_run_core_h']}",
    f"next_D={result['ladder_termination']['next_size']}",
    f"next_projected_core_h={next_projection}",
    f"status_runtime={spec['status_runtime']}",
    "remote_cleanup=raw/cleanup.json",
])
for deviation in spec["deviations"]:
    lines.append(
        f"deviation rule={deviation['rule']} what={deviation['what']} evidence={deviation['evidence']}"
    )
(cell_dir / "run.log").write_text("\n".join(lines) + "\n")
