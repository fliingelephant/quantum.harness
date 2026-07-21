#!/bin/bash
# Validation / bug-gate: VUMPS D=2 (thermodynamic limit) + finite DMRG L=8.
# Resource flags (-p/-c/-t) are supplied by scripts/harness_slurm.sh at submit.
#SBATCH -J aklt-mps-val
#SBATCH -o results/validate/slurm-%j.out
#SBATCH -e results/validate/slurm-%j.out
export JULIAUP_SKIP_SELF_UPDATE=1
export BLAS_THREADS=${SLURM_CPUS_PER_TASK:-4}
export TOL=1e-12
export MAXITER=200
export D_LIST="2"
export L_LIST="8"
export FIN_D=8
export OUT_JSON=results/validate/manifest.json
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mps || exit 1
mkdir -p results/validate
echo "HOST=$(hostname) CORES=${SLURM_CPUS_PER_TASK} START=$(date +%T)"
julia --project=env work/aklt_mps.jl
echo "EXIT=$? END=$(date +%T)"
