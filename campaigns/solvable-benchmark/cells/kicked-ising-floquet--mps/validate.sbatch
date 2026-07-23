#!/bin/bash
#SBATCH -J kif_mps_val
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--mps/validate-%j.out
# Bug gate: Route-A (time-direction MPO-trace) vs dense-ED oracle per realization
# at L=8,10; Route-B (space-direction folded transfer matrix, exact) vs BKP 2t-1.
set -eo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--mps
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
export MKL_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
ORACLE=/hpc2hdd/home/hzhou361/quantum.harness/.knowledge/solvable/kicked-ising-floquet/oracle.py
.venv/bin/python sff_kicked_ising.py validate --oracle "$ORACLE" --nreal 2000 --seed 7 --out validate_out.json
echo "SCRIPT_EXIT=$?"
