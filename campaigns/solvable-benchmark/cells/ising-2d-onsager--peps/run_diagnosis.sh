#!/bin/bash
set -euo pipefail

CELL_SLUG="ising-2d-onsager--peps"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${CELL_SLUG}"
ENV_DIR="${CELL_ROOT}/env"
DEPOT_DIR="${CELL_ROOT}/depot"
OUTPUT_DIR="results/ising-2d-onsager--peps-energy-diagnosis"

mkdir -p "$ENV_DIR" "$DEPOT_DIR" "$OUTPUT_DIR"
export JULIA_DEPOT_PATH="${DEPOT_DIR}:${HOME}/.julia"
export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export JULIA_PKG_PRECOMPILE_AUTO=0
export PYTHONUNBUFFERED=1

echo "PROGRESS stage=diagnostic_env_start env=$ENV_DIR"
cp scripts/ising-2d-onsager--peps_Project.toml "$ENV_DIR/Project.toml"
cp scripts/ising-2d-onsager--peps_Manifest.toml "$ENV_DIR/Manifest.toml"
julia --project="$ENV_DIR" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
julia --project="$ENV_DIR" -e 'using TensorKit, JSON; println("PROGRESS stage=diagnostic_env_ready packages=ok")'
julia --threads="$JULIA_NUM_THREADS" --project="$ENV_DIR" \
    scripts/ising-2d-onsager--peps_diagnose_energy.jl "$OUTPUT_DIR/diagnosis.json"
cp "$ENV_DIR/Project.toml" "$OUTPUT_DIR/Project.toml"
cp "$ENV_DIR/Manifest.toml" "$OUTPUT_DIR/Manifest.toml"
echo "PROGRESS stage=diagnostic_complete output=$OUTPUT_DIR/diagnosis.json"
