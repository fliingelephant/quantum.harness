#!/usr/bin/env bash
#SBATCH --job-name=hub-mps-d256-frontier
#SBATCH --output=/dev/null
#SBATCH --error=/dev/null

# Frontier: D=256 VUMPS to bnorm <= 1e-10 as a resumable chain. The runner
# auto-resumes from /hpc2hdd/.../ckpt-d256.bin when present; the in-script wall
# guard (2:40) checkpoints and exits 5 before the 2:55 Slurm limit kills.
# Submit with --cpus 16 --time 02:55:00; resubmit unchanged until exit 0.
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export HUBBARD_MAXITER=1500
export HUBBARD_WALL_BUDGET_S=9600
exec bash scripts/hubbard-1d-lieb-wu--mps-run_frontier.sh 256
