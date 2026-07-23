#!/usr/bin/env bash
# Emit a per-run sbatch script for an LMG SSE run on hpc2. Config is baked in
# (harness_slurm.sh's single-job path forwards no custom env). Each array task
# runs one independent chain (seed = SLURM_ARRAY_TASK_ID) at the given sizes.
#
# usage: mk_run_sbatch.sh TAG NS BETAS SWEEPS THERM ARRAY_N MEM BINSIZE > run_TAG.sbatch
#   TAG      run label / output subdir
#   NS       comma list of N        (usually one big N for a hero run)
#   BETAS    comma list of beta
#   SWEEPS   measurement sweeps
#   THERM    thermalization sweeps
#   ARRAY_N  number of independent seeds (1 = single chain)
#   MEM      per-task memory request, e.g. 180G (12*N^2 bytes for the bond list)
#   BINSIZE  saved-bin granularity (default 100; keep sweeps/binsize >= ~20 bins)
set -euo pipefail
TAG="$1"; NS="$2"; BETAS="$3"; SWEEPS="$4"; THERM="$5"; ARRAY_N="${6:-1}"; MEM="${7:-8G}"; BINSIZE="${8:-100}"
cat <<EOF
#!/bin/bash -l
#SBATCH -J lmg-$TAG
#SBATCH -a 1-$ARRAY_N
#SBATCH --mem=$MEM
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--qmc
export LMG_NS="$NS"
export LMG_BETAS="$BETAS"
export LMG_SWEEPS=$SWEEPS
export LMG_THERM=$THERM
export LMG_BINSIZE=$BINSIZE
export LMG_SEED=\$SLURM_ARRAY_TASK_ID
export LMG_TAG="${TAG}_s\${SLURM_ARRAY_TASK_ID}"
export LMG_OUTDIR="results/$TAG"
echo "host=\$(hostname) task=\$SLURM_ARRAY_TASK_ID threads=\${SLURM_CPUS_PER_TASK:-1} start=\$(date -Is)"
julia --project=. -t \${SLURM_CPUS_PER_TASK:-1} lmg_run.jl run
echo "task=\$SLURM_ARRAY_TASK_ID end=\$(date -Is)"
EOF
