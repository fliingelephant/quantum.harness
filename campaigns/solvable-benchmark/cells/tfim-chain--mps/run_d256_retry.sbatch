#!/usr/bin/env bash
#SBATCH --output=results/tfim-chain--mps/retry-%j.slurm.log
#SBATCH --error=results/tfim-chain--mps/retry-%j.slurm.log
set -euo pipefail
export TFIM_SEED_OFFSET=1
exec scripts/tfim-chain--mps-run-rung.sh 256
