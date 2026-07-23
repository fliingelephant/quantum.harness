#!/bin/bash
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--peps/slurm-%j.out
# Run 2 — largest size (dense ladder t≤tdense + kernel-fused Krylov TL ramp above).
# Resource flags (-p/-c/-t) are supplied by scripts/harness_slurm.sh at submit time.
set -e
cd /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--peps
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-32}
export JULIA_NUM_THREADS=1
echo "host=$(hostname) cpus=${SLURM_CPUS_PER_TASK} start=$(date -u +%FT%TZ)"
/hpc2hdd/home/hzhou361/.juliaup/bin/julia --project=. sff_peps_tm.jl frontier.json
echo "end=$(date -u +%FT%TZ) exit=$?"
