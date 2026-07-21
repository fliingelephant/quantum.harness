#!/usr/bin/env bash
#SBATCH --job-name=hub-mps-d256-leg
#SBATCH --output=/dev/null
#SBATCH --error=/dev/null

# Debug-partition leg of the D=256 chain (30-min wall cap, instant start):
# auto-resumes from ckpt-d256.bin, wall guard at 1650 s leaves 150 s for the
# post-guard tail (measured 12-23 s twice). Each leg advances ~62 iterations;
# chain with --dependency=afterany until exit 0 — a leg starting from an
# already-converged checkpoint is a 1-iteration no-op that exits 0.
# Submit with --partition debug --cpus 16 --time 00:30:00.
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export HUBBARD_MAXITER=1500
export HUBBARD_WALL_BUDGET_S=1650
exec bash scripts/hubbard-1d-lieb-wu--mps-run_frontier.sh 256
