#!/bin/bash
# LTRG toric-code FRONTIER job (i64m512u, 64 cores). Pushes the free-energy size
# scan to the largest torus reachable under the per-run caps (<=100 core-h,
# <=3h wall). The boundary SVD is O(2^{3W/2}); nsteps=8 is verified to hold the
# free energy at <=1e-10 vs the analytic oracle in this regime (convergence rate
# tanh(beta)^W shrinks with W, so large W converges faster). Each size writes its
# own JSON immediately so a walltime kill still preserves every completed size.
set -uo pipefail
export JULIAUP_SKIP_SELF_UPDATE=1
export PATH=/opt/slurm/bin:$PATH
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-64}
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-64}
WORK=/hpc2hdd/home/hzhou361/harness-runs/toric-code--ltrg
cd "$WORK"
JL="julia --project=$WORK/env $WORK/toric_ltrg.jl"
echo "== FRONTIER node=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} blas=$OPENBLAS_NUM_THREADS start=$(date -Is) =="
for WL in 24 26 27; do
  echo "== frontier W=L=$WL n=$((2*WL*WL)) t=$(date -Is) =="
  $JL --W $WL --L $WL --Dc 2 --nsteps 8 --thermo false --betas 0.5,1.0,2.0 \
      --output "$WORK/res_${WL}x${WL}_front.json"
  echo "== done W=L=$WL t=$(date -Is) =="
done
echo "== FRONTIER DONE $(date -Is) =="
