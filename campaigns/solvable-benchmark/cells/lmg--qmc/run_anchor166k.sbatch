#!/bin/bash -l
#SBATCH -J lmg-anchor166k
#SBATCH -a 1-1
#SBATCH --mem=310G
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--qmc
export LMG_NS="166000"
export LMG_BETAS="20"
export LMG_SWEEPS=1200
export LMG_THERM=300
export LMG_BINSIZE=50
export LMG_SEED=$SLURM_ARRAY_TASK_ID
export LMG_TAG="anchor166k_s${SLURM_ARRAY_TASK_ID}"
export LMG_OUTDIR="results/anchor166k"
echo "host=$(hostname) task=$SLURM_ARRAY_TASK_ID threads=${SLURM_CPUS_PER_TASK:-1} start=$(date -Is)"
julia --project=. -t ${SLURM_CPUS_PER_TASK:-1} lmg_run.jl run
echo "task=$SLURM_ARRAY_TASK_ID end=$(date -Is)"
