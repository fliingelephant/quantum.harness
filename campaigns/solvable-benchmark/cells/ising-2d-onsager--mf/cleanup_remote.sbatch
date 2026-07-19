#!/usr/bin/env bash
#SBATCH --output=results/ising-2d-onsager--mf-cleanup/cleanup-%j.out
set -euo pipefail

target="/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--mf"
test "$target" = "/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--mf"
rm -rf -- "$target"
printf 'PROGRESS removed %s\n' "$target"
