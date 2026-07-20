#!/usr/bin/env python3
import json
import math
import shutil
from pathlib import Path


repo = Path(__file__).resolve().parents[4]
cell_dir = Path(__file__).resolve().parent
result_root = repo / "results"
jobs = [
    (10007933, 6, "debug", 2, 1200),
    (10007938, 6, "debug", 2, 300),
    (10007941, 10, "i64m512u", 4, 600),
    (10007943, 12, "i64m512u", 8, 1800),
    (10007946, 14, "i64m512u", 16, 3600),
    (10007952, 16, "i64m512u", 16, 3600),
    (10007982, 18, "i64m512u", 16, 21600),
]

accounting = {}
for line in (result_root / "hubbard-1d-lieb-wu--ed-accounting/sacct-raw.psv").read_text().splitlines():
    fields = line.split("|")
    accounting[int(fields[0])] = {
        "state": fields[1],
        "exit_code": fields[2],
        "cpus": int(fields[3]),
        "wall_s": int(fields[4]),
        "cpu_time_raw": int(fields[5]),
        "submitted": fields[6] + "+08:00",
        "started": fields[7] + "+08:00",
        "ended": fields[8] + "+08:00",
        "partition": fields[9],
    }

all_events = [json.loads(line) for line in (cell_dir / "monitor-events.jsonl").read_text().splitlines()]
thermo_oracle = -0.5737293678984545
finite_l6_oracle = -0.6114510298121615
runs = []
for job_id, size, partition, cpus, requested_wall_s in jobs:
    acct = accounting[job_id]
    events = [event for event in all_events if event["job_id"] == job_id]
    pending = next(
        (
            event.get("pending_reason")
            for event in events
            if event.get("state") == "PENDING" and event.get("pending_reason") not in (None, "None")
        ),
        None,
    )
    obs = []
    if acct["state"] == "COMPLETED":
        manifest_path = result_root / f"hubbard-1d-lieb-wu--ed-L{size}/cells/L{size}/manifest.json"
        manifest = json.loads(manifest_path.read_text())
        value = manifest["observation"]["e0_per_site"]
        obs.append(
            {
                "name": "e0_per_site",
                "value": value,
                "oracle": thermo_oracle,
                "rel_err": abs(value - thermo_oracle) / abs(thermo_oracle),
                "sigma": None,
            }
        )
        if size == 6:
            obs.append(
                {
                    "name": "e0_per_site_finite_L6_crosscheck",
                    "value": value,
                    "oracle": finite_l6_oracle,
                    "rel_err": abs(value - finite_l6_oracle) / abs(finite_l6_oracle),
                    "sigma": None,
                }
            )
    runs.append(
        {
            "size": size,
            "slurm_job": job_id,
            "partition": partition,
            "core_h_request": cpus * requested_wall_s / 3600,
            "core_h_sacct": acct["cpu_time_raw"] / 3600,
            "wall_s": acct["wall_s"],
            "state": acct["state"],
            "exit_code": acct["exit_code"],
            "timeline": {
                "submitted": acct["submitted"],
                "started": acct["started"],
                "ended": acct["ended"],
            },
            "pending_reason": pending,
            "monitor_events": events,
            "obs": obs,
        }
    )

d18 = math.comb(18, 9) ** 2
d20 = math.comb(20, 10) ** 2
l18_wall_s = accounting[10007982]["wall_s"]
l20_projected_wall_s = l18_wall_s * (d20 / d18) * (20 / 18)
projection = {
    "from_size": 18,
    "to_size": 20,
    "from_block_dim": d18,
    "to_block_dim": d20,
    "dimension_ratio": d20 / d18,
    "term_count_ratio": 20 / 18,
    "from_wall_s_sacct": l18_wall_s,
    "projected_wall_s": l20_projected_wall_s,
    "cores": 16,
    "projected_core_h": l20_projected_wall_s * 16 / 3600,
    "single_run_cap_core_h": 100.0,
    "formula": "wall20=wall18*(D20/D18)*(20/18), using Lanczos matvec work proportional to z*D",
}
(cell_dir / "projection.json").write_text(json.dumps(projection, indent=2, sort_keys=True) + "\n")

log_lines = [
    "CELL hubbard-1d-lieb-wu--ed",
    "BASE_COMMIT e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "WORKER_MODEL gpt-5.6-sol",
    "SETUP H=-sum_<i,sigma>(c^dagger_i,sigma c_i+1,sigma+h.c.)+4 sum_i n_i,up n_i,down; t=1; PBC; N_up=N_down=L/2",
    "ORACLE e0_thermodynamic_U4=-0.5737293678984545 e0_ed_per_site_L6=-0.6114510298121615",
    "ATTEMPT1 Context7 outage evidence preserved in run-attempt1.log",
    "R3_ENDPOINT L18 completed; L20 projected_core_h=1209.3232592592592 exceeds per-run cap=100.0",
    "ACCOUNTING CPUTimeRaw_total_s=291636 core_hours_total=81.01 largest_single_run_core_h=75.37333333333333",
]
for job_id, size, _, _, _ in jobs:
    log_lines.append(f"\n===== SLURM job={job_id} size={size} state={accounting[job_id]['state']} =====")
    slurm_log = result_root / f"hubbard-1d-lieb-wu--ed-L{size}/slurm-{job_id}_1.out"
    log_lines.extend(slurm_log.read_text(errors="replace").splitlines())
cleanup_log = result_root / "hubbard-1d-lieb-wu--ed-cleanup/slurm-10009095.out"
log_lines.append("\n===== SLURM job=10009095 administrative cleanup =====")
log_lines.extend(cleanup_log.read_text(errors="replace").splitlines())
(cell_dir / "run.log").write_text("\n".join(log_lines) + "\n")

run_log_lines = (cell_dir / "run.log").read_text().splitlines()
api_error_line = next(i for i, line in enumerate(run_log_lines, 1) if "unsupported keyword argument" in line)
stall_line = next(
    i for i, line in enumerate((cell_dir / "monitor-events.jsonl").read_text().splitlines(), 1)
    if '"event": "stall"' in line and '"job_id": 10007938' in line
)
cadence_line = next(
    i for i, line in enumerate((cell_dir / "monitor-events.jsonl").read_text().splitlines(), 1)
    if '"job_id": 10007982' in line and "check=57 state=" in line
)
deviations = [
    {
        "cell": "hubbard-1d-lieb-wu--ed",
        "rule": "R8/R7",
        "what": "Context7 failed on all three permitted XDiag documentation-resolution attempts; used the canonical in-repo XDiag tool card and API reference as the documentation of record.",
        "why": "The audit redo identifies the documentation outage as an interaction-gate fork and explicitly requires this recorded fallback; no method, Hamiltonian, or solver route changed.",
        "evidence": "campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--ed/run-attempt1.log:10",
    },
    {
        "cell": "hubbard-1d-lieb-wu--ed",
        "rule": "R4/R7",
        "what": "Removed the documented backend argument from Electron(L,nup,ndn) after installed XDiag v0.5.0 rejected both the keyword form and the in-repo reference's positional signature.",
        "why": "The installed Electron constructor exposes only the three-argument fixed-charge form; using it preserves XDiag's package basis, fixed sector, Hamiltonian, and Lanczos route.",
        "evidence": f"campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--ed/run.log:{api_error_line}",
    },
    {
        "cell": "hubbard-1d-lieb-wu--ed",
        "rule": "R14/R7",
        "what": "The first monitor version emitted a false stall event for completed retry job 10007938 after the scheduler entry had disappeared and the manifest was already fetched; the heartbeat parser was corrected before production rungs.",
        "why": "It compared an old zero-tick environment heartbeat after completion instead of evaluating only new heartbeats while RUNNING; no physics retry or cancellation followed from the false event.",
        "evidence": f"campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--ed/monitor-events.jsonl:{stall_line}",
    },
    {
        "cell": "hubbard-1d-lieb-wu--ed",
        "rule": "R14/R7",
        "what": "The 4.71-hour L=18 run used 57 queue checks, marginally above R14's approximate 10-50-check target.",
        "why": "The 5-minute cadence was retained through a run that lasted longer than its rate projection so each interval had fresh CPU and output evidence; no checks were blind waits.",
        "evidence": f"campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--ed/monitor-events.jsonl:{cadence_line}",
    },
]

core_hours_total = sum(run["core_h_sacct"] for run in runs)
artifacts = [
    "Project.toml",
    "Manifest.toml",
    "choices.json",
    "result.json",
    "worker-report.md",
    "run.log",
    "monitor-events.jsonl",
    "accounting.tsv",
    "projection.json",
    "cleanup-evidence.json",
    "hubbard_ed.jl",
    "hubbard-1d-lieb-wu--ed_run.sh",
    "submit_rung.sh",
    "monitor_job.py",
    "collect_accounting.sh",
    "cleanup_remote.sh",
    "assemble_results.py",
    "validate_cell.py",
    "plot_ladder.py",
    "ladder.png",
    "run-attempt1.log",
    "result-attempt1.json",
    "worker-report-attempt1.md",
    "ladder-attempt1.png",
    "plot_ladder_attempt1.py",
    "worker-stdout.attempt1.log",
    "worker-stdout.log",
    "audit-findings.md",
    "submission-10007933.json",
    "submission-10007938.json",
    "submission-10007941.json",
    "submission-10007943.json",
    "submission-10007946.json",
    "submission-10007952.json",
    "submission-10007982.json",
]
result = {
    "cell": "hubbard-1d-lieb-wu--ed",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "matrix-free Lanczos for one extremal ground-state eigenpair in fixed N_up=N_down=L/2",
    "software": "XDiag.jl v0.5.0",
    "status_runtime": "COMPLETED",
    "failure": None,
    "unsuitable": None,
    "runs": runs,
    "core_hours_total": core_hours_total,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours_total >= 200.0,
    "deviations": deviations,
    "artifacts": artifacts,
}
(cell_dir / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")

accounting_lines = ["job_id\tsize\tstate\texit_code\tpartition\twall_s\tcpu_time_raw_s\tcore_h"]
for run in runs:
    accounting_lines.append(
        f"{run['slurm_job']}\t{run['size']}\t{run['state']}\t{run['exit_code']}\t"
        f"{run['partition']}\t{run['wall_s']}\t{round(run['core_h_sacct'] * 3600)}\t{run['core_h_sacct']:.15g}"
    )
(cell_dir / "accounting.tsv").write_text("\n".join(accounting_lines) + "\n")

shutil.copy2(result_root / "hubbard-1d-lieb-wu--ed-L18/cells/L18/Project.toml", cell_dir / "Project.toml")
shutil.copy2(result_root / "hubbard-1d-lieb-wu--ed-L18/cells/L18/Manifest.toml", cell_dir / "Manifest.toml")
(cell_dir / "cleanup-evidence.json").write_text(
    json.dumps(
        {
            "slurm_job": 10009095,
            "target": "/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--ed",
            "removed": "stage=cleanup_complete" in cleanup_log.read_text(),
            "evidence": "run.log:" + str(
                next(
                    i
                    for i, line in enumerate((cell_dir / "run.log").read_text().splitlines(), 1)
                    if "stage=cleanup_complete" in line
                )
            ),
        },
        indent=2,
        sort_keys=True,
    )
    + "\n"
)

l6_value = runs[1]["obs"][0]["value"]
l18_value = runs[-1]["obs"][0]["value"]
report = f"""# Worker report — hubbard-1d-lieb-wu × ED

`status_runtime: COMPLETED`. Matrix-free XDiag Lanczos reached **L=18**, fixed `N_up=N_down=9`, block dimension `2363904400`, with `E0/L={l18_value:.16f}` versus the thermodynamic Lieb-Wu value `{thermo_oracle:.16f}` (`rel_err={abs(l18_value-thermo_oracle)/abs(thermo_oracle):.16g}`).

## Setup and route

The run used `t=1`, `U=4`, periodic boundaries, half filling, and one ground-state eigenpair in the fixed spin-resolved particle-number sector. Translation and parity were deliberately unresolved, as preserved by the audit redo scope. XDiag v0.5.0 ran matrix-free `eig0` with `precision=1e-12`, `max_iterations=1000`, and `random_seed=42`.

## Ladder evidence

| L | D | E0/L | rel. error vs thermodynamic oracle | sacct core-h |
|---:|---:|---:|---:|---:|
"""
for run in runs:
    if run["state"] == "COMPLETED":
        manifest = json.loads((result_root / f"hubbard-1d-lieb-wu--ed-L{run['size']}/cells/L{run['size']}/manifest.json").read_text())
        report += (
            f"| {run['size']} | {manifest['observation']['block_dim']} | {run['obs'][0]['value']:.16f} | "
            f"{run['obs'][0]['rel_err']:.9g} | {run['core_h_sacct']:.9g} |\n"
        )
report += f"""

The L=6 retry gives `E0/L={l6_value:.16f}`, matching the oracle's exact finite-L value to absolute error `{abs(l6_value-finite_l6_oracle):.16g}`. Every completed rung matched its combinatorial block dimension; Hermiticity errors were below `1.2e-16`.

The first L=6 allocation failed at the installed-package boundary before diagonalization because XDiag v0.5.0 rejected the documented Electron `backend` argument. The three-argument Electron constructor was then used unchanged for every successful rung. The earlier Context7 outage and one false post-completion stall event are retained as structured deviations.

## Legal ladder endpoint

The measured L=18 run used `{accounting[10007982]['cpu_time_raw']/3600:.15g}` core-h. With `D18={d18}`, `D20={d20}`, and the method card's matvec work `z*D`, its measured `{l18_wall_s}` s wall time projects L=20 to `{l20_projected_wall_s:.15g}` s on 16 cores, or `{l20_projected_wall_s*16/3600:.15g}` core-h. This exceeds the 100 core-h single-run cap, so L=20 was not submitted.

Total physics allocation use, including the failed smoke, was `{core_hours_total:.15g}` core-h from `sacct CPUTimeRaw`; the 200 core-h fuse did not trip. All seven physics submissions were immediately status-checked, tailed to progress, and monitored through queue exit. The isolated Julia manifest was fetched and the exact remote cell environment was removed after verification.

Artifacts: `hubbard_ed.jl` is the runnable calculation; `hubbard-1d-lieb-wu--ed_run.sh` owns the isolated environment and flushed heartbeat; `result.json`, `accounting.tsv`, `monitor-events.jsonl`, and `run.log` carry the raw record; `ladder.png` plots energy and cost geometry.
"""
(cell_dir / "worker-report.md").write_text(report)
