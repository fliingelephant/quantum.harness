#!/usr/bin/env bash
set -euo pipefail

cell_slug="ising-2d-onsager--mf"
remote_run_dir="/hpc2hdd/home/hzhou361/harness-runs/${cell_slug}"
task_index="${SLURM_ARRAY_TASK_ID:-1}"
repo_dir="${SLURM_SUBMIT_DIR:?SLURM_SUBMIT_DIR is required}"

readarray -t run_fields < <(RUN_SPEC="$HARNESS_RUN_SPEC" TASK_INDEX="$task_index" python3 - <<'PY'
import json
import os

with open(os.environ["RUN_SPEC"], encoding="utf-8") as handle:
    cell = json.load(handle)["cells"][int(os.environ["TASK_INDEX"]) - 1]
print(cell["cell_id"])
print(cell["params"]["L"])
PY
)
cell_id="${run_fields[0]}"
L="${run_fields[1]}"
result_dir="$(dirname "$HARNESS_RUN_SPEC")/cells/${cell_id}"

mkdir -p "$remote_run_dir" "$result_dir"
cp "$repo_dir/scripts/ising-2d-onsager--mf_Project.toml" "$remote_run_dir/Project.toml"
export PATH="$HOME/.juliaup/bin:$PATH"
export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export PYTHONUNBUFFERED=1

julia --project="$remote_run_dir" -e 'using Pkg; Pkg.resolve(); Pkg.instantiate()'

julia --project="$remote_run_dir" "$repo_dir/scripts/ising-2d-onsager--mf_ising_mf.jl" \
    "$L" "$result_dir/manifest.json"
cp "$remote_run_dir/Project.toml" "$(dirname "$HARNESS_RUN_SPEC")/Project.toml"
cp "$remote_run_dir/Manifest.toml" "$(dirname "$HARNESS_RUN_SPEC")/Manifest.toml"
