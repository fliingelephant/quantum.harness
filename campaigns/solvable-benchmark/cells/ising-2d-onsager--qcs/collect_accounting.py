#!/usr/bin/env python3
"""Fetch and normalize Slurm accounting needed by the campaign schema."""

import pathlib
import subprocess


cell_dir = pathlib.Path(__file__).resolve().parent
jobs = [10007892, 10007895, 10007897, 10007901, 10007908]
columns = "JobIDRaw,State,ExitCode,AllocCPUS,ElapsedRaw,CPUTimeRaw,Submit,Start,End,MaxRSS"

for job in jobs:
    output = subprocess.run(
        [
            "ssh",
            "-o",
            "BatchMode=yes",
            "hpc2",
            f"/opt/slurm/bin/sacct -j {job} -n -P --format={columns}",
        ],
        check=True,
        text=True,
        capture_output=True,
    ).stdout
    rows = [line.split("|") for line in output.splitlines() if line.strip()]
    main = next(row for row in rows if row[0] == str(job))
    batch = next((row for row in rows if row[0] == f"{job}.batch"), None)
    if batch and batch[9]:
        main[9] = batch[9]
    (cell_dir / f"sacct-{job}.txt").write_text("|".join(main) + "\n")
    print(f"job={job} state={main[1]} cpu_s={main[5]} max_rss={main[9]}", flush=True)
