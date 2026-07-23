#!/bin/bash -l
# Bug gate + rate/memory probe: N=100 (oracle validation) plus N=1000, 10000
# (O(N^2)-bond memory + per-sweep rate on cluster hardware). Single core, one
# process runs all three N sequentially at beta=24. Partition/time/cpus set by
# harness_slurm.sh submit flags.
#SBATCH -J lmg-buggate
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--qmc
export LMG_NS="100,1000,10000"
export LMG_BETAS="12,20,28"
export LMG_SWEEPS=15000
export LMG_THERM=3000
export LMG_BINSIZE=150
export LMG_SEED=1
export LMG_TAG="buggate"
export LMG_OUTDIR="results/buggate"
echo "host=$(hostname) start=$(date -Is)"
julia --project=. lmg_run.jl run
echo "end=$(date -Is)"
