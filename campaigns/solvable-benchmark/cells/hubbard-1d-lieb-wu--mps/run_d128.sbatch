#!/usr/bin/env bash
#SBATCH --job-name=hubbard-mps-d128
#SBATCH --output=/dev/null
#SBATCH --error=/dev/null
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
exec bash scripts/hubbard-1d-lieb-wu--mps-run_rung.sh 128
