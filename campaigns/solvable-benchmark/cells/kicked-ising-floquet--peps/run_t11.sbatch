#!/bin/bash
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--peps/slurm-%j.out
# Run 3 — t=11 frontier via BLOCK subspace iteration (certified degenerate-
# multiplicity engine; single-vector Krylov collapses the exactly degenerate
# eigenvalue 1 — t=8 gave 10.0004 vs exact dense 18.00044). Suite order
# t=7,8,9 (block-vs-dense/BKP validation), t=11 (frontier), t=10 (if time).
# Resource flags (-p/-c/-t) are supplied by scripts/harness_slurm.sh at submit time.
set -e
cd /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--peps
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-12}
export JULIA_NUM_THREADS=1
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK} start=$(date -u +%FT%TZ)"
/hpc2hdd/home/hzhou361/.juliaup/bin/julia --project=. sff_peps_tm.jl t11.json
echo "end=$(date -u +%FT%TZ) exit=$?"
