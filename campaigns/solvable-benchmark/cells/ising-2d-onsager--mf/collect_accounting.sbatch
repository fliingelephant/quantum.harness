#!/usr/bin/env bash
#SBATCH --output=results/ising-2d-onsager--mf-accounting/collector-%j.out
set -euo pipefail

output_dir="results/ising-2d-onsager--mf-accounting"
mkdir -p "$output_dir"
/opt/slurm/bin/sacct -X \
    -j 10007526,10007530,10007532,10007565 \
    --format=JobIDRaw,JobName,Partition,State,ExitCode,AllocCPUS,ElapsedRaw,CPUTimeRaw,MaxRSS,Submit,Start,End \
    -P > "$output_dir/sacct.txt"
printf 'PROGRESS accounting captured for jobs 10007526,10007530,10007532,10007565\n'
