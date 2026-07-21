#!/bin/bash
#SBATCH -p debug
#SBATCH -c 16
#SBATCH -t 00:30:00
#SBATCH -J aklt-peps-val
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--peps/out/slurm-%j.out
# Validation (bug gate + rate measurement) -- cell aklt-chain--peps, method-peps.
# AKLT chain as a decoupled-chains InfinitePEPS (exact D=2), CTMRG frontier=chi_env.
# debug partition: idle nodes, instant start, 30-min cap, 16 cores/user (free tier).
# Small chi ladder 2..16 confirms machine-exact e0/site + correlators and times CTMRG.
set -e
export JULIAUP_SKIP_SELF_UPDATE=1
export PYTHONUNBUFFERED=1
CELL=/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--peps
cd "$CELL"
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK} start=$(date -Is)"
julia --project=julia-env aklt_peps.jl out/result_validate.json 2 3 4 6 8 16
echo "end=$(date -Is)"
