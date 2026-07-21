#!/bin/bash
# Frontier: VUMPS D-series (cost-knob demo — energy stays -2/3 exactly as D grows;
# the AKLT state is exactly chi=2) + finite-L DMRG ladder (E/(L-1) = -2/3 at every L,
# finite axis unbounded). The honest "largest size" is the thermodynamic limit (D=2).
# Resource flags (-p/-c/-t) are supplied by scripts/harness_slurm.sh at submit.
#SBATCH -J aklt-mps-front
#SBATCH -o results/frontier/slurm-%j.out
#SBATCH -e results/frontier/slurm-%j.out
export JULIAUP_SKIP_SELF_UPDATE=1
export BLAS_THREADS=${SLURM_CPUS_PER_TASK:-4}
export TOL=1e-12
export MAXITER=200
export D_LIST="2 3 4 6 8"
export L_LIST="8 32 128 512"
export FIN_D=8
export OUT_JSON=results/frontier/manifest.json
cd /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mps || exit 1
mkdir -p results/frontier
echo "HOST=$(hostname) CORES=${SLURM_CPUS_PER_TASK} START=$(date +%T)"
julia --project=env work/aklt_mps.jl
echo "EXIT=$? END=$(date +%T)"
