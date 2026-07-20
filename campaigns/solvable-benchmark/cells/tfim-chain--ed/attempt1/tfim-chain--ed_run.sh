#!/bin/bash
set -euo pipefail

CELL_SLUG="tfim-chain--ed"
REMOTE_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${CELL_SLUG}"
ENV_DIR="${REMOTE_ROOT}/env"
DEPOT_DIR="${REMOTE_ROOT}/depot"
RUN_SPEC="${HARNESS_RUN_SPEC:?HARNESS_RUN_SPEC is required}"
TASK_ID="${SLURM_ARRAY_TASK_ID:-1}"
RUN_NAME="$(basename "$(dirname "$RUN_SPEC")")"
CELL_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["cell_id"])' "$RUN_SPEC" "$TASK_ID")"
L="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["params"]["L"])' "$RUN_SPEC" "$TASK_ID")"
OUTPUT_DIR="results/${RUN_NAME}/cells/${CELL_ID}"

mkdir -p "$ENV_DIR" "$DEPOT_DIR" "$OUTPUT_DIR"
echo "PROGRESS stage=env_start L=$L env=$ENV_DIR"
cp "scripts/tfim-chain--ed_Project.toml" "$ENV_DIR/Project.toml"
export JULIA_DEPOT_PATH="$DEPOT_DIR"
export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export PYTHONUNBUFFERED=1

julia --project="$ENV_DIR" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
cp "$ENV_DIR/Project.toml" "$OUTPUT_DIR/Project.toml"
cp "$ENV_DIR/Manifest.toml" "$OUTPUT_DIR/Manifest.toml"
echo "PROGRESS stage=env_ready julia=$(julia --version) threads=$JULIA_NUM_THREADS"

julia --project="$ENV_DIR" "scripts/tfim-chain--ed_tfim_ed.jl" "$L" "$OUTPUT_DIR/observables.tsv"

python3 - "$OUTPUT_DIR" "$L" <<'PY'
import csv
import json
import os
import sys

output_dir, L = sys.argv[1], int(sys.argv[2])
with open(os.path.join(output_dir, "observables.tsv"), newline="") as handle:
    row = next(csv.DictReader(handle, delimiter="\t"))
numeric_float = {
    "e0", "e0_per_site", "residual", "hermiticity_error", "matvec_s",
    "solve_wall_s", "precision",
}
numeric_int = {
    "L", "block_dim", "expected_dim", "vector_bytes",
    "solver_memory_estimate_bytes", "max_iterations", "random_seed", "threads",
}
for key in numeric_float:
    row[key] = float(row[key])
for key in numeric_int:
    row[key] = int(row[key])
manifest = {
    "status": "ok",
    "cell": "tfim-chain--ed",
    "L": L,
    "hamiltonian": "-J sum sigma_z sigma_z - h sum sigma_x",
    "J": 1.0,
    "h": 1.0,
    "boundary": "PBC",
    "sector": "translation k=0; internal Z2 unresolved",
    "route": "matrix-free Lanczos ground-state eigenpair",
    "software": "XDiag.jl",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "observation": row,
}
with open(os.path.join(output_dir, "manifest.json"), "w") as handle:
    json.dump(manifest, handle, indent=2, sort_keys=True)
    handle.write("\n")
PY

echo "PROGRESS stage=manifest_ready path=$OUTPUT_DIR/manifest.json"

