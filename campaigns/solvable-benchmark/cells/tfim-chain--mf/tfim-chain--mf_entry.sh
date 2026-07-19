#!/usr/bin/env bash
set -euo pipefail

cell_slug="tfim-chain--mf"
remote_run_dir="/hpc2hdd/home/hzhou361/harness-runs/${cell_slug}"
task_index="${SLURM_ARRAY_TASK_ID:-1}"
repo_dir="${SLURM_SUBMIT_DIR:?SLURM_SUBMIT_DIR is required}"

L="$({ RUN_SPEC="$HARNESS_RUN_SPEC" TASK_INDEX="$task_index" python3 - <<'PY'
import json
import os

with open(os.environ["RUN_SPEC"], encoding="utf-8") as handle:
    spec = json.load(handle)
print(spec["cells"][int(os.environ["TASK_INDEX"]) - 1]["params"]["L"])
PY
})"

mkdir -p "$remote_run_dir" "$repo_dir/results/$cell_slug/raw"
cp "$repo_dir/scripts/tfim-chain--mf_Project.toml" "$remote_run_dir/Project.toml"
export PATH="$HOME/.juliaup/bin:$PATH"
export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export PYTHONUNBUFFERED=1

if [[ ! -f "$remote_run_dir/Manifest.toml" ]]; then
    julia --project="$remote_run_dir" -e 'using Pkg; Pkg.resolve(); Pkg.instantiate()'
fi

output="$repo_dir/results/$cell_slug/raw/L${L}.json"
julia --project="$remote_run_dir" "$repo_dir/scripts/tfim-chain--mf_scf.jl" "$L" "$output"
cp "$remote_run_dir/Project.toml" "$repo_dir/results/$cell_slug/Project.toml"
cp "$remote_run_dir/Manifest.toml" "$repo_dir/results/$cell_slug/Manifest.toml"
