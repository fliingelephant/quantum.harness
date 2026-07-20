#!/bin/bash
#SBATCH --job-name=hub-mps-d256-r2
#SBATCH --partition=i64m512u
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH --output=/dev/null
#SBATCH --error=/dev/null

set -euo pipefail
export HUBBARD_MAXITER=1000
exec /hpc2hdd/home/hzhou361/quantum.harness/campaigns/solvable-benchmark/cells/hubbard-1d-lieb-wu--mps/run_rung.sh 256
