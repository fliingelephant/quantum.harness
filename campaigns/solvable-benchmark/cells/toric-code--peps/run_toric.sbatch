#!/bin/bash
#SBATCH -p debug
#SBATCH -c 16
#SBATCH -t 00:30:00
#SBATCH -J toric-peps
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/toric-code--peps/out/slurm-%j.out
# Recorded PEPS/CTMRG toric-code benchmark (cell toric-code--peps, method-peps).
# Exact D=2 toric-code iPEPS, sector-pure biased CTMRG init; frontier = chi_env.
# debug partition: idle nodes, instant start, 30-min cap (i64m512u is saturated,
# ~1 day queue). 16 cores = the profile's debug user_core_limit; BLAS threads
# help the chi*D^2 SVDs at the top chi points. Budget <= 16c x 0.5h = 8 core-h.
# chi ascending + incremental JSON: a walltime kill only loses the top point.
set -e
export JULIAUP_SKIP_SELF_UPDATE=1
export PYTHONUNBUFFERED=1
CELL=/hpc2hdd/home/hzhou361/harness-runs/toric-code--peps
cd "$CELL"
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK} start=$(date -Is)"
julia --project=julia-env toric_ctmrg_final.jl out/result.json 2 4 8 16 32 64 128 256 512 1024 2048
echo "end=$(date -Is)"
