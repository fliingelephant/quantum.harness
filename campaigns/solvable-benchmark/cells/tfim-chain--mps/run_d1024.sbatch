#!/bin/bash
#SBATCH --job-name=tfim-mps-d1024
#SBATCH --output=slurm-%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
exec bash scripts/tfim-chain--mps-run_rung.sh 1024

