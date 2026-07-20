#!/bin/bash
set -euo pipefail

RUN_DIR="results/hubbard-1d-lieb-wu--ed-accounting"
JOB_IDS="$(paste -sd, "$RUN_DIR/jobids.txt")"
mkdir -p "$RUN_DIR"
echo "PROGRESS stage=accounting_start job_ids=$JOB_IDS"
/opt/slurm/bin/sacct \
    -j "$JOB_IDS" \
    -X \
    -n \
    -P \
    --units=K \
    --format=JobIDRaw,State,ExitCode,AllocCPUS,ElapsedRaw,CPUTimeRAW,Submit,Start,End,Partition,MaxRSS \
    > "$RUN_DIR/sacct-raw.psv"
echo "PROGRESS stage=accounting_complete output=$RUN_DIR/sacct-raw.psv"

