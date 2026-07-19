#!/bin/bash
set -euo pipefail

CELL_SLUG="ising-2d-onsager--ed"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${CELL_SLUG}"
ENV_DIR="${CELL_ROOT}/env"
DEPOT_DIR="${CELL_ROOT}/depot"
export ENV_DIR
RUN_SPEC="${HARNESS_RUN_SPEC:?HARNESS_RUN_SPEC is required}"
TASK_ID="${SLURM_ARRAY_TASK_ID:-1}"
RUN_NAME="$(basename "$(dirname "$RUN_SPEC")")"
CELL_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["cell_id"])' "$RUN_SPEC" "$TASK_ID")"
L="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["params"]["L"])' "$RUN_SPEC" "$TASK_ID")"
T="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["params"]["T"])' "$RUN_SPEC" "$TASK_ID")"
ORACLE_LOGZ="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["params"]["oracle_logZ"])' "$RUN_SPEC" "$TASK_ID")"
ORACLE_INTERNAL_ENERGY="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["params"]["oracle_internal_energy"])' "$RUN_SPEC" "$TASK_ID")"
OUTPUT_DIR="results/${RUN_NAME}/cells/${CELL_ID}"

mkdir -p "$ENV_DIR" "$DEPOT_DIR" "$OUTPUT_DIR"
echo "PROGRESS stage=env_start L=$L env=$ENV_DIR"
cp "scripts/ising-2d-onsager--ed_Project.toml" "$ENV_DIR/Project.toml"
export JULIA_DEPOT_PATH="$DEPOT_DIR"
export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export PYTHONUNBUFFERED=1

julia --project="$ENV_DIR" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
cp "$ENV_DIR/Project.toml" "$OUTPUT_DIR/Project.toml"
cp "$ENV_DIR/Manifest.toml" "$OUTPUT_DIR/Manifest.toml"
echo "PROGRESS stage=env_ready julia=$(julia --version) threads=$JULIA_NUM_THREADS"

julia --project="$ENV_DIR" "scripts/ising-2d-onsager--ed_ising_ed.jl" \
    "$L" "$T" "$ORACLE_LOGZ" "$ORACLE_INTERNAL_ENERGY" "$OUTPUT_DIR/observables.tsv"

python3 - "$OUTPUT_DIR" "$RUN_SPEC" "$TASK_ID" <<'PY'
import csv
import json
import os
import subprocess
import sys

output_dir, run_spec, task_id = sys.argv[1], sys.argv[2], int(sys.argv[3])
cell = json.load(open(run_spec))["cells"][task_id - 1]
with open(os.path.join(output_dir, "observables.tsv"), newline="") as handle:
    row = next(csv.DictReader(handle, delimiter="\t"))
for key in {
    "T", "logZ", "oracle_logZ", "logZ_rel_err", "internal_energy_per_site",
    "oracle_internal_energy", "internal_energy_rel_err", "hermiticity_error",
    "matrix_wall_s", "eigensolve_wall_s",
}:
    row[key] = float(row[key])
for key in {"L", "N", "full_dim", "max_block_dim", "max_dense_memory_estimate_bytes", "threads"}:
    row[key] = int(row[key])
version = subprocess.check_output(
    ["julia", f"--project={os.environ['ENV_DIR']}", "-e", "using XDiag; print(pkgversion(XDiag))"],
    text=True,
).strip()
manifest = {
    "status": "ok",
    "cell": "ising-2d-onsager--ed",
    "size": row["L"],
    "hamiltonian": "-J sum_<ij> s_i s_j with s_i=2*S_i^z",
    "J": 1.0,
    "temperature": row["T"],
    "boundary": "square torus PBC",
    "sectors": "all nup=0..N summed exactly; spatial symmetries deliberately unresolved",
    "route": "dense full ED in every fixed-nup sector",
    "software": f"XDiag.jl {version}",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "observation": row,
    "oracle_source": cell["params"]["oracle_source"],
}
with open(os.path.join(output_dir, "manifest.json"), "w") as handle:
    json.dump(manifest, handle, indent=2, sort_keys=True)
    handle.write("\n")
PY

echo "PROGRESS stage=manifest_ready path=$OUTPUT_DIR/manifest.json"
