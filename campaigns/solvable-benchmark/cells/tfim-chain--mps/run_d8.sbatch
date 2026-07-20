#!/usr/bin/env bash
#SBATCH --job-name=tfim-mps-d8
#SBATCH --output=results/tfim-chain--mps/d8-%j.slurm.log
#SBATCH --error=results/tfim-chain--mps/d8-%j.slurm.log
set -euo pipefail
exec scripts/tfim-chain--mps-run-rung.sh 8
