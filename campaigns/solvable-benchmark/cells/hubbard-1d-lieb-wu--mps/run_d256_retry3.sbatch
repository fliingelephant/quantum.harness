#!/usr/bin/env bash
#SBATCH --job-name=hubbard-mps-d256-r3
#SBATCH --output=/dev/null
#SBATCH --error=/dev/null

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export HUBBARD_MAXITER=1000
exec bash scripts/hubbard-1d-lieb-wu--mps-run_rung.sh 256
