#!/usr/bin/env bash
#SBATCH --job-name=tfim-mps-d1024
#SBATCH --output=results/tfim-chain--mps/d1024-%j.slurm.log
#SBATCH --error=results/tfim-chain--mps/d1024-%j.slurm.log
set -euo pipefail
exec scripts/tfim-chain--mps-run-rung.sh 1024
