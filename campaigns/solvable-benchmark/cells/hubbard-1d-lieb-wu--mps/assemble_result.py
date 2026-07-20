#!/usr/bin/env python3
import csv
import json
from pathlib import Path


cell_dir = Path(__file__).resolve().parent
spec = json.loads((cell_dir / "run-specs.json").read_text())

with (cell_dir / "raw" / "accounting" / "sacct.tsv").open(newline="") as stream:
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
    diagnostics = {"slurm_state": row["State"], "exit_code": row["ExitCode"]}
    if rung is not None:
        obs.append({
            "name": "e0_per_site",
            "value": rung["e0_per_site"],
            "oracle": rung["oracle"],
            "rel_err": rung["rel_err"],
            "sigma": None,
        })
        diagnostics.update({
            "density": rung["density"],
            "bnorm": rung["bnorm"],
            "reported_error": rung["reported_error"],
            "converged": rung["converged"],
            "iterations": rung["iterations"],
            "maxiter": rung["maxiter"],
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
        "core_h_sacct": int(row["CPUTimeRaw"]) / 3600,
        "wall_s": int(row["ElapsedRaw"]),
        "timeline": {
            "submitted": row["Submit"],
            "started": row["Start"],
            "ended": row["End"],
        },
        "pending_reason": attempt["pending_reason"],
        "monitor_events": attempt["monitor_events"],
        "obs": obs,
        "diagnostics": diagnostics,
    })

core_hours = sum(run["core_h_sacct"] for run in runs)
result = {
    "cell": "hubbard-1d-lieb-wu--mps",
    "base_commit": spec["base_commit"],
    "worker_model": spec["worker_model"],
    "method_route": "VUMPS infinite uniform MPS",
    "software": "MPSKit.jl with MPSKitModels.jl and TensorKit.jl",
    "status_runtime": spec["status_runtime"],
    "failure": spec["failure"],
    "unsuitable": None,
    "runs": runs,
    "ladder_termination": spec["ladder_termination"],
    "core_hours_total": core_hours,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours >= 200,
    "deviations": spec["deviations"],
    "artifacts": spec["artifacts"],
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2) + "\n")

lines = [
    "hubbard-1d-lieb-wu--mps raw run log",
    f"base_commit={spec['base_commit']}",
    "hamiltonian=H=-sum(cdagger_i_sigma*c_(i+1)_sigma+h.c.)+4*sum(n_i_up*n_i_down); t=1; half filling; infinite chain",
    "oracle_command=cd .knowledge/solvable && uv run python hubbard-1d-lieb-wu/oracle.py --U 4.0",
    "oracle_e0_thermodynamic=-0.5737293678984545",
    "documentation_lookup=Context7 CLI attempted twice outside sandbox; both returned fetch failed; no web fallback used",
    "precheck=hpc2 SSH OK; debug and i64m512u available; live i64m512u probe found idle nodes",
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
        f"rel_err={observation['rel_err'] if observation else 'null'} "
        f"bnorm={run['diagnostics'].get('bnorm', 'null')}"
    )
    for event in run["monitor_events"]:
        lines.append(
            f"monitor job={run['slurm_job']} t={event['t']} event={event['event']} note={event['note']}"
        )
lines.extend([
    f"core_hours_total={core_hours}",
    f"largest_single_run_core_h={result['largest_single_run_core_h']}",
    f"ladder_termination={json.dumps(spec['ladder_termination'], sort_keys=True)}",
    f"status_runtime={spec['status_runtime']}",
    "remote_cleanup=raw/cleanup/cleanup.json",
])
(cell_dir / "run.log").write_text("\n".join(lines) + "\n")
