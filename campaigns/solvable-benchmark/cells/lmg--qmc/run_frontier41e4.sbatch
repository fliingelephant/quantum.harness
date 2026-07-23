#!/bin/bash -l
#SBATCH -J lmg-frontier41e4
#SBATCH -a 1-1
#SBATCH --mem=1900G
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--qmc
export LMG_NS="410000"
export LMG_BETAS="16"
export LMG_SWEEPS=800
export LMG_THERM=250
export LMG_BINSIZE=40
export LMG_SEED=$SLURM_ARRAY_TASK_ID
export LMG_TAG="frontier41e4_s${SLURM_ARRAY_TASK_ID}"
export LMG_OUTDIR="results/frontier41e4"
echo "host=$(hostname) task=$SLURM_ARRAY_TASK_ID threads=${SLURM_CPUS_PER_TASK:-1} start=$(date -Is)"
julia --project=. -t ${SLURM_CPUS_PER_TASK:-1} lmg_run.jl run
echo "task=$SLURM_ARRAY_TASK_ID end=$(date -Is)"
