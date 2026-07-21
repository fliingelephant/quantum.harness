#!/bin/bash
# LTRG toric-code frontier rung W=26 (debug partition, 16 cores, 30-min cap).
# Single beta=1.0, nsteps=4: power-iteration rate tanh(1)^26 ~ 8.6e-4/step puts
# the Rayleigh-quotient error at the machine floor; expected wall ~5-8 min.
set -uo pipefail
export JULIAUP_SKIP_SELF_UPDATE=1
export PATH=/opt/slurm/bin:$PATH
NT=${SLURM_CPUS_PER_TASK:-16}
export OPENBLAS_NUM_THREADS=$NT
export OMP_NUM_THREADS=$NT
WORK=/hpc2hdd/home/hzhou361/harness-runs/toric-code--ltrg
cd "$WORK"
echo "== W=26 rung node=$(hostname) cpus=$NT start=$(date -Is) =="
julia -t $NT --project=$WORK/env $WORK/toric_ltrg.jl \
  --W 26 --L 26 --Dc 2 --nsteps 4 --thermo false --betas 1.0 \
  --output "$WORK/res_26x26_front.json"
echo "== done W=26 t=$(date -Is) =="
