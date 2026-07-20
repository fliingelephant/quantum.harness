#!/usr/bin/env python3
"""Double L until the next projection exceeds R2 or a rung hits a hard wall."""

import datetime as dt
import json
import math
import pathlib
import re
import subprocess
import sys


cell_dir = pathlib.Path(__file__).resolve().parent
repo = cell_dir.parents[3]
size = int(sys.argv[1]) if len(sys.argv) > 1 else 16
projected_elapsed_s = 120.0

while True:
    requested_s = min(100 * 3600, max(600, math.ceil(2.5 * projected_elapsed_s / 60) * 60))
    walltime = f"{requested_s // 3600:02d}:{requested_s % 3600 // 60:02d}:{requested_s % 60:02d}"
    run = f"tfim-chain--polyopt-L{size}-d3-r2"
    submitted = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    submission = subprocess.run(
        [
            "bash",
            str(cell_dir / "submit_cell_job.sh"),
            run,
            str(size),
            "3",
            "i64m512u",
            walltime,
            "1",
            "2",
        ],
        cwd=repo,
        text=True,
        capture_output=True,
        check=True,
    )
    match = re.search(r"^job_id:\s+(\d+)$", submission.stdout, re.MULTILINE)
    if match is None:
        raise RuntimeError(submission.stdout + submission.stderr)
    job_id = int(match.group(1))
    print(f"LADDER submitted size={size} job={job_id} walltime={walltime}", flush=True)

    immediate = subprocess.run(
        [str(repo / "scripts/harness_slurm.sh"), "status", str(job_id)],
        cwd=repo,
        text=True,
        capture_output=True,
        check=True,
    )
    print(immediate.stdout.strip(), flush=True)
    interval = max(10, requested_s // 40)
    monitor = subprocess.run(
        [
            sys.executable,
            str(cell_dir / "monitor_job.py"),
            run,
            str(job_id),
            "--submitted",
            submitted,
            "--interval",
            str(interval),
            "--max-checks",
            "60",
        ],
        cwd=repo,
        text=True,
    )
    if monitor.returncode != 0:
        print(f"LADDER hard-wall size={size} job={job_id} monitor_return={monitor.returncode}", flush=True)
        break

    manifest_path = repo / "results" / run / "manifest.json"
    if not manifest_path.is_file():
        print(f"LADDER hard-wall size={size} job={job_id} manifest=missing", flush=True)
        break
    manifest = json.loads(manifest_path.read_text())
    if manifest["status"] != "ok":
        print(f"LADDER hard-wall size={size} job={job_id} solver_status={manifest['termination_status']}", flush=True)
        break

    sacct_line = (cell_dir / f"sacct-{job_id}.txt").read_text().splitlines()[0]
    fields = sacct_line.split("|")
    elapsed_s = int(fields[4])
    cpu_time_raw_s = int(fields[5])
    print(
        f"LADDER completed size={size} job={job_id} elapsed_s={elapsed_s} "
        f"cpu_time_raw_s={cpu_time_raw_s} max_block={manifest['moment_matrix_max_block']} "
        f"e_lb_per_site={manifest['energy_lower_bound_per_site']}",
        flush=True,
    )

    next_size = 2 * size
    projected_elapsed_s = max(2.5 * elapsed_s, 2.0 * manifest["assembly_s"])
    projected_core_h = projected_elapsed_s / 3600
    if projected_core_h > 100:
        with (cell_dir / "run.log").open("a") as handle:
            handle.write(
                f"{dt.datetime.now(dt.timezone.utc).isoformat()} event=budget-stop "
                f"next_size={next_size} projected_core_h={projected_core_h}\n"
            )
        print(
            f"LADDER budget-stop next_size={next_size} projected_core_h={projected_core_h}",
            flush=True,
        )
        break
    size = next_size
