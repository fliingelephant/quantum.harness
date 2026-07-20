#!/usr/bin/env bash
#SBATCH --job-name=tfim-mps-d16
#SBATCH --output=results/tfim-chain--mps/d16-%j.slurm.log
#SBATCH --error=results/tfim-chain--mps/d16-%j.slurm.log
set -euo pipefail
exec scripts/tfim-chain--mps-run-rung.sh 16
