#!/bin/bash
#SBATCH -J tc-mps-dbg
#SBATCH -p debug
#SBATCH -c 16
#SBATCH -t 00:28:00
#SBATCH -o results/debug/slurm-%j.out
# Toric-code x MPS bug-gate + correctness on the FREE debug partition (16 cores):
# torus L=2,3 must reproduce oracle E0=-8,-18; cylinders W=4..9 confirm e0=-1,
# flat entanglement S=(W-1)ln2, and the exact bond dim D*=2^(W-1).
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
mkdir -p results/debug
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-16}
export JULIA_NUM_THREADS=1
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK:-?} start=$(date -Is)"
julia --project=. -t 1 --startup-file=no toric_dmrg.jl \
    --spec spec_debug.json --out results/debug --threads "${SLURM_CPUS_PER_TASK:-16}"
echo "end=$(date -Is)"
