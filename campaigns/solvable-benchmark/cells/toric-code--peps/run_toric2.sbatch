#!/bin/bash
#SBATCH -p debug
#SBATCH -c 16
#SBATCH -t 00:30:00
#SBATCH -J toric-peps2
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/toric-code--peps/out/slurm-%j.out
# Continuation: chi=512 (safe) + chi=1024 attempt (rides the 30-min wall).
# maxiter=30/tol=1e-8: init is the exact fixed point; larger maxiter only spins
# at the degenerate-spectrum residual floor (measured 10x cost, no gain).
set -e
export JULIAUP_SKIP_SELF_UPDATE=1
CELL=/hpc2hdd/home/hzhou361/harness-runs/toric-code--peps
cd "$CELL"
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK} start=$(date -Is)"
julia --project=julia-env toric_ctmrg_final.jl out/result2.json 512 1024
echo "end=$(date -Is)"
