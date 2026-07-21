#!/usr/bin/env bash
#SBATCH --job-name=hub-mps-d256-cont
#SBATCH --output=/dev/null
#SBATCH --error=/dev/null

# Continuation leg of the D=256 chain: auto-resumes from ckpt-d256.bin (stage A
# parked at iter 820, bnorm 2.89e-10; ~140-170 iterations remain). Sized for a
# 1:45 window: wall guard at 5400 s, post-guard tail measured at ~23 s.
# Submit with --cpus 16 --time 01:45:00.
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export HUBBARD_MAXITER=1500
export HUBBARD_WALL_BUDGET_S=5400
exec bash scripts/hubbard-1d-lieb-wu--mps-run_frontier.sh 256
