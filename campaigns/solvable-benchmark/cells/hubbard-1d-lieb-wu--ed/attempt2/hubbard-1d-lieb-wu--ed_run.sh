#!/bin/bash
set -euo pipefail

CELL_SLUG="hubbard-1d-lieb-wu--ed"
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
cp "scripts/hubbard-1d-lieb-wu--ed_Project.toml" "$ENV_DIR/Project.toml"
export JULIA_DEPOT_PATH="$DEPOT_DIR"
export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export PYTHONUNBUFFERED=1

julia --project="$ENV_DIR" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
cp "$ENV_DIR/Project.toml" "$OUTPUT_DIR/Project.toml"
cp "$ENV_DIR/Manifest.toml" "$OUTPUT_DIR/Manifest.toml"
echo "PROGRESS stage=env_ready julia=$(julia --version) julia_threads=$JULIA_NUM_THREADS omp_threads=$OMP_NUM_THREADS"

set +e
julia --project="$ENV_DIR" "scripts/hubbard-1d-lieb-wu--ed_hubbard_ed.jl" "$L" "$OUTPUT_DIR/observables.tsv" &
JULIA_PID=$!
while kill -0 "$JULIA_PID" 2>/dev/null; do
    CPU_TICKS="$(awk '{print $14+$15}' "/proc/${JULIA_PID}/stat" 2>/dev/null || true)"
    RSS_KB="$(awk '/VmRSS/{print $2}' "/proc/${JULIA_PID}/status" 2>/dev/null || true)"
    echo "PROGRESS stage=heartbeat L=$L pid=$JULIA_PID cpu_ticks=${CPU_TICKS:-unavailable} rss_kb=${RSS_KB:-unavailable}"
    sleep 30
done
wait "$JULIA_PID"
JULIA_STATUS=$?
set -e
if [[ "$JULIA_STATUS" -ne 0 ]]; then
    echo "PROGRESS stage=julia_failed L=$L exit=$JULIA_STATUS"
    exit "$JULIA_STATUS"
fi

python3 - "$OUTPUT_DIR" "$L" <<'PY'
import csv
import json
import os
import sys

output_dir, size = sys.argv[1], int(sys.argv[2])
with open(os.path.join(output_dir, "observables.tsv"), newline="") as handle:
    row = next(csv.DictReader(handle, delimiter="\t"))
for key in (
    "e0", "e0_per_site", "residual", "hermiticity_error", "matvec_s",
    "solve_wall_s", "precision",
):
    row[key] = float(row[key])
for key in (
    "L", "nup", "ndn", "block_dim", "expected_dim", "vector_bytes",
    "solver_memory_estimate_bytes", "max_iterations", "random_seed",
    "julia_threads",
):
    row[key] = int(row[key])
manifest = {
    "status": "ok",
    "cell": "hubbard-1d-lieb-wu--ed",
    "L": size,
    "hamiltonian": "-sum_<i,sigma>(c†_i,sigma c_(i+1),sigma+h.c.) + U sum_i n_i,up n_i,down",
    "t": 1.0,
    "U": 4.0,
    "boundary": "PBC",
    "sector": f"N_up=N_down={size // 2}; spatial symmetries deliberately unresolved",
    "route": "matrix-free Lanczos ground-state eigenpair",
    "software": "XDiag.jl",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "oracle_e0_thermodynamic": -0.5737293678984545,
    "oracle_e0_finite_L6": -0.6114510298121615 if size == 6 else None,
    "observation": row,
}
with open(os.path.join(output_dir, "manifest.json"), "w") as handle:
    json.dump(manifest, handle, indent=2, sort_keys=True)
    handle.write("\n")
PY

echo "PROGRESS stage=manifest_ready path=$OUTPUT_DIR/manifest.json"

