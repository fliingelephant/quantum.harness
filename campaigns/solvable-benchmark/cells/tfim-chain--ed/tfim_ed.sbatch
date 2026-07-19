#!/bin/bash
#SBATCH --job-name=tfim-ed
#SBATCH --output=results/tfim-chain--ed/slurm-%A_%a.out

set -euo pipefail

repo="$SLURM_SUBMIT_DIR"
sizes=(8 12 16 20 24 28 32 36 40)
task_id="${SLURM_ARRAY_TASK_ID:?submit one rung with --extra=--array=<n>-<n>}"
L="${sizes[$((task_id - 1))]}"
result_dir="$repo/results/tfim-chain--ed/L${L}"
scratch_dir="/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--ed/${SLURM_JOB_ID}/L${L}"

mkdir -p "$result_dir" "$scratch_dir"
export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export PYTHONUNBUFFERED=1

echo "progress stage=start L=$L job=${SLURM_JOB_ID} host=$(hostname) scratch=$scratch_dir"
cd "$scratch_dir"
julia --project="$repo/julia-env" \
    "$repo/campaigns/solvable-benchmark/cells/tfim-chain--ed/tfim_ed.jl" \
    "$L" "$scratch_dir/raw-result.json" 2>&1 | tee "$scratch_dir/compute.log"
cp "$scratch_dir/raw-result.json" "$scratch_dir/compute.log" "$result_dir/"
echo "progress stage=artifacts-copied L=$L result_dir=$result_dir"
