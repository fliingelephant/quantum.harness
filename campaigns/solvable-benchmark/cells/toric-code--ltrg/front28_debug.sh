#!/bin/bash
# LTRG toric-code frontier rung W=28 (debug partition, 16 cores, 30-min cap).
# Single beta=1.0, nsteps=4: power-iteration rate tanh(1)^28 ~ 4.9e-4/step puts
# the Rayleigh-quotient error at the machine floor; expected wall ~10-18 min.
set -uo pipefail
export JULIAUP_SKIP_SELF_UPDATE=1
export PATH=/opt/slurm/bin:$PATH
NT=${SLURM_CPUS_PER_TASK:-16}
export OPENBLAS_NUM_THREADS=$NT
export OMP_NUM_THREADS=$NT
WORK=/hpc2hdd/home/hzhou361/harness-runs/toric-code--ltrg
cd "$WORK"
echo "== W=28 rung node=$(hostname) cpus=$NT start=$(date -Is) =="
julia -t $NT --project=$WORK/env $WORK/toric_ltrg.jl \
  --W 28 --L 28 --Dc 2 --nsteps 2 --thermo false --betas 1.0 \
  --output "$WORK/res_28x28_front.json"
echo "== done W=28 t=$(date -Is) =="
