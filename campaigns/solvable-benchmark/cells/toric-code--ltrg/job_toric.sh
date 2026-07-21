#!/bin/bash
# LTRG toric-code benchmark job (single-node, hpc2). Runs the oracle-scale
# validation, a gsd/gap confirmation at a larger torus, and a free-energy size
# scan to the frontier. Each julia call writes its own JSON immediately, so a
# tail timeout still preserves every completed size.
set -uo pipefail
export JULIAUP_SKIP_SELF_UPDATE=1
export PATH=/opt/slurm/bin:$PATH
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
WORK=/hpc2hdd/home/hzhou361/harness-runs/toric-code--ltrg
cd "$WORK"
JL="julia --project=$WORK/env $WORK/toric_ltrg.jl"
echo "== node=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} blas=$OPENBLAS_NUM_THREADS start=$(date -Is) =="

# 1) oracle-scale validation (W=L=3, n=18): full thermodynamics -> f, gsd, gap
$JL --W 3  --L 3  --Dc 2 --output "$WORK/res_3x3.json"   --grid "$WORK/grid_3x3.csv"

# 2) gsd/gap size-independence check at a larger torus (W=L=10, n=200)
$JL --W 10 --L 10 --Dc 2 --output "$WORK/res_10x10.json" --grid "$WORK/grid_10x10.csv"

# 3) free-energy size scan (frontier), f at beta = 0.5,1,2 (thermo off)
for WL in 12 16 20 22 24; do
  echo "== frontier W=L=$WL n=$((2*WL*WL)) t=$(date -Is) =="
  $JL --W $WL --L $WL --Dc 2 --thermo false --betas 0.5,1.0,2.0 --output "$WORK/res_${WL}x${WL}.json"
done
echo "== DONE $(date -Is) =="
