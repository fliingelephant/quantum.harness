#!/bin/bash
#SBATCH -p debug
#SBATCH -c 16
#SBATCH -t 00:30:00
#SBATCH -J aklt-peps-fro
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--peps/out/slurm-%j.out
# Frontier chi_env sweep -- cell aklt-chain--peps, method-peps.
# AKLT chain as a decoupled-chains InfinitePEPS (exact D=2); D^2=4 so accuracy is
# machine-exact for every chi_env >= 4 and chi_env is a pure COST knob (cf. the
# banked toric-code--peps finding). Push chi_env as high as the 30-min debug wall
# allows; ascending order + incremental JSON so a walltime kill only trims the top.
set -e
export JULIAUP_SKIP_SELF_UPDATE=1
export PYTHONUNBUFFERED=1
CELL=/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--peps
cd "$CELL"
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK} start=$(date -Is)"
julia --project=julia-env aklt_peps.jl out/result_frontier.json 32 64 128 256 512 1024 2048 4096
echo "end=$(date -Is)"
