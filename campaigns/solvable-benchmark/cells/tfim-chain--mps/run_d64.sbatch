#!/usr/bin/env bash
#SBATCH --job-name=tfim-mps-d64
#SBATCH --output=results/tfim-chain--mps/d64-%j.slurm.log
#SBATCH --error=results/tfim-chain--mps/d64-%j.slurm.log
set -euo pipefail
exec scripts/tfim-chain--mps-run-rung.sh 64
