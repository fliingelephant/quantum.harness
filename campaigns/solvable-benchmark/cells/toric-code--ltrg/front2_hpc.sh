#!/bin/bash
# LTRG toric-code FRONTIER-2 (i64m512r, 64 cores). Ladder {W=26 3-beta, W=28 1-beta}
# with the multithreaded row-apply (julia -t N; verified exact vs O(4^W) reference,
# 116x faster after de-boxing). Each size banks its own JSON, so a wall kill keeps
# every completed rung. nsteps=8 matches the banked W=24 protocol; the W=28 point
# runs beta=1.0 / nsteps=4 (power-iteration rate tanh(1)^28 ~ 5e-4 -> machine floor).
set -uo pipefail
export JULIAUP_SKIP_SELF_UPDATE=1
export PATH=/opt/slurm/bin:$PATH
NT=${SLURM_CPUS_PER_TASK:-64}
export OPENBLAS_NUM_THREADS=$NT
export OMP_NUM_THREADS=$NT
WORK=/hpc2hdd/home/hzhou361/harness-runs/toric-code--ltrg
cd "$WORK"
JL="julia -t $NT --project=$WORK/env $WORK/toric_ltrg.jl"
echo "== FRONTIER-2 node=$(hostname) cpus=$NT start=$(date -Is) =="
$JL --W 26 --L 26 --Dc 2 --nsteps 8 --thermo false --betas 0.5,1.0,2.0 \
    --output "$WORK/res_26x26_front.json"
echo "== done W=26 t=$(date -Is) =="
$JL --W 28 --L 28 --Dc 2 --nsteps 4 --thermo false --betas 1.0 \
    --output "$WORK/res_28x28_front.json"
echo "== done W=28 t=$(date -Is) =="
echo "== FRONTIER-2 DONE $(date -Is) =="
