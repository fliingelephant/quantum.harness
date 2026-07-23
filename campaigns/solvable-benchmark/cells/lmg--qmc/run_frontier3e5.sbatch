#!/bin/bash -l
#SBATCH -J lmg-frontier3e5
#SBATCH -a 1-1
#SBATCH --mem=1030G
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--qmc
export LMG_NS="300000"
export LMG_BETAS="12"
export LMG_SWEEPS=950
export LMG_THERM=250
export LMG_BINSIZE=50
export LMG_SEED=$SLURM_ARRAY_TASK_ID
export LMG_TAG="frontier3e5_s${SLURM_ARRAY_TASK_ID}"
export LMG_OUTDIR="results/frontier3e5"
echo "host=$(hostname) task=$SLURM_ARRAY_TASK_ID threads=${SLURM_CPUS_PER_TASK:-1} start=$(date -Is)"
julia --project=. -t ${SLURM_CPUS_PER_TASK:-1} lmg_run.jl run
echo "task=$SLURM_ARRAY_TASK_ID end=$(date -Is)"
