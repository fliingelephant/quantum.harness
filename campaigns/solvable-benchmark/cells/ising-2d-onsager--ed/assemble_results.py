#!/usr/bin/env python3
import datetime as dt
import json
import math
import pathlib
import shutil
import subprocess
from zoneinfo import ZoneInfo


CELL_DIR = pathlib.Path(__file__).resolve().parent
REPO = CELL_DIR.parents[3]
NEW_JOBS = [
    {"job": 10006811, "size": 4, "run": "ising-2d-onsager--ed-ftlm-L4", "role": "ftlm-smoke-attempt"},
    {"job": 10006819, "size": 4, "run": "ising-2d-onsager--ed-ftlm-L4", "role": "ftlm-smoke"},
    {"job": 10006825, "size": 4, "run": "ising-2d-onsager--ed-ftlm-L4", "role": "ftlm-depth-check"},
    {"job": 10006839, "size": 4, "run": "ising-2d-onsager--ed-ftlm-L4", "role": "ftlm-exact-diagnostic"},
    {"job": 10006847, "size": 4, "run": "ising-2d-onsager--ed-tpq-L4", "role": "tpq-smoke"},
    {"job": 10006849, "size": 5, "run": "ising-2d-onsager--ed-tpq-L5", "role": "tpq-production"},
]


def utc_from_cluster(value):
    local = dt.datetime.fromisoformat(value).replace(tzinfo=ZoneInfo("Asia/Hong_Kong"))
    return local.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


job_ids = ",".join(str(item["job"]) for item in NEW_JOBS)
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
(CELL_DIR / "sacct-redo.txt").write_text(accounting)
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
        "started": utc_from_cluster(started),
        "ended": utc_from_cluster(ended),
        "alloc_cpus": int(alloc_cpus),
        "max_rss": max_rss or None,
    }

ftlm_observation = json.loads(
    (REPO / "results/ising-2d-onsager--ed-ftlm-L4/cells/ftlm-L4/manifest.json").read_text()
)["observation"]
tpq_l4_dir = REPO / "results/ising-2d-onsager--ed-tpq-L4/cells/ftlm-L4"
tpq_l5_dir = REPO / "results/ising-2d-onsager--ed-tpq-L5/cells/tpq-L5"
tpq_l4_observation = json.loads((tpq_l4_dir / "manifest.json").read_text())["observation"]
tpq_l5_observation = json.loads((tpq_l5_dir / "manifest.json").read_text())["observation"]

new_runs = []
for item in NEW_JOBS:
    job = item["job"]
    submission = json.loads((CELL_DIR / f"submission-{job}.json").read_text())
    raw = sacct[job]
    events = [
        json.loads(line)
        for line in (CELL_DIR / f"monitor-{job}.jsonl").read_text().splitlines()
        if line
    ]
    pending = (CELL_DIR / f"pending-{job}.txt").read_text().strip() or None
    hours, minutes, seconds = (int(part) for part in submission["walltime_request"].split(":"))
    request_s = 3600 * hours + 60 * minutes + seconds
    run = {
        "size": item["size"],
        "slurm_job": job,
        "partition": submission["partition"],
        "state": raw["state"],
        "role": item["role"],
        "core_h_request": submission["cpus"] * request_s / 3600.0,
        "core_h_sacct": raw["cpu_time_raw"] / 3600.0,
        "wall_s": raw["elapsed_s"],
        "timeline": {
            "submitted": submission["submitted"],
            "started": raw["started"],
            "ended": raw["ended"],
        },
        "pending_reason": pending,
        "monitor_events": [
            {"t": event["t"], "event": event["event"], "note": event["note"]}
            for event in events
        ],
        "obs": [],
    }
    if raw["state"] == "COMPLETED":
        observation = (
            tpq_l5_observation
            if job == 10006849
            else tpq_l4_observation
            if job == 10006847
            else ftlm_observation
        )
        run["obs"] = [
            {
                "name": "internal_energy_per_site",
                "value": observation["internal_energy_per_site"],
                "oracle": observation["reference_internal_energy"],
                "rel_err": observation["internal_energy_rel_err"],
                "sigma": observation["internal_energy_sigma"],
            },
            {
                "name": "logZ_finite",
                "value": observation["logZ"],
                "oracle": observation["oracle_logZ"],
                "rel_err": observation["logZ_rel_err"],
                "sigma": observation["logZ_sigma"],
            },
        ]
    else:
        run["failure"] = {
            "stage": "lanczos-degeneracy",
            "evidence": "campaigns/solvable-benchmark/cells/ising-2d-onsager--ed/slurm-10006811.out:162",
        }
    source_log = REPO / "results" / item["run"] / f"slurm-{job}.out"
    shutil.copy2(source_log, CELL_DIR / source_log.name)
    new_runs.append(run)

shutil.copy2(
    REPO / "results/ising-2d-onsager--ed-ftlm-L4/cells/ftlm-L4/manifest.json",
    CELL_DIR / "manifest-ftlm-L4.json",
)
shutil.copy2(tpq_l4_dir / "manifest.json", CELL_DIR / "manifest-tpq-L4.json")
shutil.copy2(tpq_l5_dir / "manifest.json", CELL_DIR / "manifest-tpq-L5.json")
shutil.copy2(tpq_l5_dir / "observables.tsv", CELL_DIR / "observables-tpq-L5.tsv")
shutil.copy2(tpq_l5_dir / "uv.lock", CELL_DIR / "uv.lock")
shutil.copy2(tpq_l5_dir / "requirements-lock.txt", CELL_DIR / "requirements-lock.txt")

existing = json.loads((CELL_DIR / "result.json").read_text())
accepted_job_ids = {10006748, 10006755, 10006757, 10006761}
accepted_runs = [run for run in existing["runs"] if run["slurm_job"] in accepted_job_ids]
runs = accepted_runs + new_runs
deviations = json.loads((CELL_DIR / "deviations-cell.json").read_text())
core_hours_total = sum(run["core_h_sacct"] for run in runs)
sampling_wall_l5 = tpq_l5_observation["random_vectors"] * tpq_l5_observation["mean_sample_wall_s"]
work_ratio_l6_l5 = (36 * 2**36) / (25 * 2**25)
projected_wall_l6 = sampling_wall_l5 * work_ratio_l6_l5
projected_core_h_l6 = 4 * projected_wall_l6 / 3600.0

artifacts = list(existing["artifacts"])
for artifact in [
    "audit-findings.md",
    "pyproject.toml",
    "uv.lock",
    "requirements-lock.txt",
    "ising_ftlm.py",
    "ising-2d-onsager--ed_ftlm_run.sh",
    "prepare_ftlm.py",
    "submit_ftlm.sh",
    "sacct-redo.txt",
    "manifest-ftlm-L4.json",
    "manifest-tpq-L4.json",
    "manifest-tpq-L5.json",
    "observables-tpq-L5.tsv",
]:
    if artifact not in artifacts:
        artifacts.append(artifact)
for item in NEW_JOBS:
    for artifact in [
        f"submission-{item['job']}.json",
        f"monitor-{item['job']}.jsonl",
        f"pending-{item['job']}.txt",
        f"slurm-{item['job']}.out",
    ]:
        if artifact not in artifacts:
            artifacts.append(artifact)

result = {
    "cell": "ising-2d-onsager--ed",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "worker_model": "gpt-5.6-sol",
    "method_route": "dense full ED through L=4; FTLM diagnosis; TPQ stochastic trace at L=5",
    "software": "XDiag.jl 0.5.0; QuSpin 0.3.7 (distribution 1.0.0)",
    "status_runtime": "COMPLETED",
    "runs": runs,
    "core_hours_total": core_hours_total,
    "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
    "fuse_tripped": core_hours_total >= 200.0,
    "ladder_termination": {
        "last_size": 5,
        "next_size": 6,
        "reason": "projected-core-hour-cap",
        "next_full_dim": 2**36,
        "next_full_vector_bytes": 2**36 * 8,
        "next_max_nup_block_dim": math.comb(36, 18),
        "next_max_nup_vector_bytes": math.comb(36, 18) * 8,
        "work_ratio_ND": work_ratio_l6_l5,
        "measured_l5_sampling_wall_s": sampling_wall_l5,
        "projected_l6_sampling_wall_s": projected_wall_l6,
        "projected_l6_core_h_at_4_cpus": projected_core_h_l6,
        "per_run_core_h_cap": 100.0,
        "evidence": "campaigns/solvable-benchmark/cells/ising-2d-onsager--ed/run.log",
    },
    "deviations": deviations,
    "artifacts": artifacts,
}
(CELL_DIR / "result.json").write_text(json.dumps(result, indent=2) + "\n")

selected = [
    next(run for run in runs if run["slurm_job"] == job)
    for job in (10006755, 10006757, 10006761, 10006847, 10006849)
]
rows = []
for run in selected:
    energy, logz = run["obs"]
    rows.append(
        f"| {run['size']} | {run['role']} | {energy['value']:.15g} | {energy['sigma'] if energy['sigma'] is not None else 'null'} | "
        f"{logz['value']:.15g} | {logz['rel_err']:.6g} | {run['core_h_sacct']:.9g} |"
    )
report = f"""# ising-2d-onsager × ED worker report

Runtime state: `COMPLETED`. For H = −Σ⟨ij⟩sᵢsⱼ, sᵢ = ±1, J = 1, T = 2 on square periodic tori, dense XDiag ED is exact through L=4 and QuSpin TPQ extends the finite-temperature trace to L=5.

| L | route | u/N | sigma(u/N) | ln Z | relative error in finite ln Z | core·h (sacct) |
|---:|---|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

The L=5 result is ln Z = {tpq_l5_observation['logZ']:.15g} ± {tpq_l5_observation['logZ_sigma']:.6g}, versus the exact finite-torus {tpq_l5_observation['oracle_logZ']:.15g}; u/N = {tpq_l5_observation['internal_energy_per_site']:.15g} ± {tpq_l5_observation['internal_energy_sigma']:.6g}. The L=4 TPQ smoke agreed with accepted dense ED within both bootstrap error bars.

FTLM itself hit a degeneracy-specific estimator wall: the QuSpin Hamiltonian's exact diagonal trace matched dense ED, but M_L=50 and 100 FTLM results were identical and outside their bootstrap budgets. TPQ is the method card's paired finite-temperature remedy and avoids resolving the massively degenerate Ritz spectrum.

The next rung L=6 has D=2^36 and N·D work {work_ratio_l6_l5:.2f} times L=5. Applying that firm work ratio to the measured L=5 sampling time alone projects {projected_core_h_l6:.3f} core·h at 4 CPUs, above the 100 core·h cap, so the ladder terminates legally at L=5. Total cell accounting, including every failed/retry/diagnostic job, is {core_hours_total:.9g} core·h.

Run TPQ with `campaigns/solvable-benchmark/cells/ising-2d-onsager--ed/submit_ftlm.sh <L> <partition> <HH:MM:SS> <cpus> 20 50 tpq`; regenerate records with `python3 campaigns/solvable-benchmark/cells/ising-2d-onsager--ed/assemble_results.py` and the figure with `python3 campaigns/solvable-benchmark/cells/ising-2d-onsager--ed/plot_ladder.py`.
"""
(CELL_DIR / "worker-report.md").write_text(report)
