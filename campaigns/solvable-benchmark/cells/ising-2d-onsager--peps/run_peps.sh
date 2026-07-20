#!/bin/bash
set -euo pipefail

CELL_SLUG="ising-2d-onsager--peps"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${CELL_SLUG}"
ENV_DIR="${CELL_ROOT}/env"
DEPOT_DIR="${CELL_ROOT}/depot"
RUN_SPEC="${HARNESS_RUN_SPEC:?HARNESS_RUN_SPEC is required}"
TASK_ID="${SLURM_ARRAY_TASK_ID:-1}"
RUN_NAME="$(basename "$(dirname "$RUN_SPEC")")"
CELL_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["cell_id"])' "$RUN_SPEC" "$TASK_ID")"
CHI_ENV="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["params"]["chi_env"])' "$RUN_SPEC" "$TASK_ID")"
OUTPUT_DIR="results/${RUN_NAME}/cells/${CELL_ID}"

mkdir -p "$ENV_DIR" "$DEPOT_DIR" "$OUTPUT_DIR"
export ENV_DIR
export JULIA_DEPOT_PATH="${DEPOT_DIR}:${HOME}/.julia"
export JULIA_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export JULIA_PKG_PRECOMPILE_AUTO=0
export PYTHONUNBUFFERED=1

echo "PROGRESS stage=env_start chi_env=$CHI_ENV env=$ENV_DIR"
if [[ ! -f "$ENV_DIR/Project.toml" ]]; then
    cp scripts/ising-2d-onsager--peps_Project.toml "$ENV_DIR/Project.toml"
fi
if [[ ! -f "$ENV_DIR/Manifest.toml" ]]; then
    julia --project="$ENV_DIR" -e 'using Pkg; Pkg.add(["PEPSKit", "TensorKit", "QuadGK", "Plots", "JSON"]); Pkg.precompile()'
else
    julia --project="$ENV_DIR" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
fi
julia --project="$ENV_DIR" -e 'using TensorKit, PEPSKit, QuadGK, JSON; println("PROGRESS stage=env_smoke packages=ok")'
cp "$ENV_DIR/Project.toml" "$OUTPUT_DIR/Project.toml"
cp "$ENV_DIR/Manifest.toml" "$OUTPUT_DIR/Manifest.toml"
echo "PROGRESS stage=env_ready julia=$(julia --version) threads=$JULIA_NUM_THREADS"

julia --threads="$JULIA_NUM_THREADS" --project="$ENV_DIR" scripts/ising-2d-onsager--peps_peps_ising.jl \
    "$RUN_SPEC" "$TASK_ID" "$OUTPUT_DIR" 2>&1 | tee "$OUTPUT_DIR/ctmrg.log"

python3 - "$OUTPUT_DIR" <<'PY'
import csv
import pathlib
import re
import sys

output_dir = pathlib.Path(sys.argv[1])
finishes = []
pattern = re.compile(r"CTMRG (conv|cancel)\s+(\d+):.*err =\s*([0-9.eE+-]+)")
for line in (output_dir / "ctmrg.log").read_text(errors="replace").splitlines():
    match = pattern.search(line)
    if match:
        finishes.append((match.group(1), int(match.group(2)), float(match.group(3))))
with (output_dir / "observables.tsv").open(newline="") as handle:
    rows = list(csv.DictReader(handle, delimiter="\t"))
if len(finishes) != len(rows):
    raise SystemExit(f"expected {len(rows)} CTMRG finish records, found {len(finishes)}")
for row, (state, iterations, residual) in zip(rows, finishes):
    row["ctmrg_iterations"] = str(iterations)
    row["ctmrg_residual"] = repr(residual)
    row["converged"] = str(state == "conv" and residual <= 1.0e-8).lower()
with (output_dir / "observables.tsv").open("w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=rows[0].keys(), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
PY

python3 - "$OUTPUT_DIR" "$RUN_SPEC" "$TASK_ID" <<'PY'
import csv
import json
import math
import os
import subprocess
import sys

output_dir, run_spec, task_id = sys.argv[1], sys.argv[2], int(sys.argv[3])
spec = json.load(open(run_spec))
cell = spec["cells"][task_id - 1]
with open(os.path.join(output_dir, "observables.tsv"), newline="") as handle:
    rows = list(csv.DictReader(handle, delimiter="\t"))
for row in rows:
    for key in {
        "T", "free_energy", "oracle_free_energy", "free_energy_rel_err",
        "magnetization_abs", "oracle_magnetization", "magnetization_rel_err",
        "internal_energy_per_site", "oracle_internal_energy", "internal_energy_rel_err",
        "thermo_internal_energy_per_site", "thermo_internal_energy_rel_err",
        "ctmrg_residual", "truncation_error", "condition_number", "wall_s",
        "tiny_tensor_rel_err", "tiny_tensor_Z", "tiny_spin_Z",
        "tiny_energy_tensor", "tiny_energy_spin", "tiny_energy_abs_err",
    }:
        row[key] = float(row[key])
    for key in {"chi_env", "ctmrg_iterations", "maxiter_used"}:
        row[key] = int(row[key])
    row["converged"] = row["converged"].lower() == "true"
    if math.isnan(row["magnetization_rel_err"]):
        row["magnetization_rel_err"] = None
    for key in {"thermo_internal_energy_per_site", "thermo_internal_energy_rel_err"}:
        if math.isnan(row[key]):
            row[key] = None

versions = {}
for package in ("PEPSKit", "TensorKit", "QuadGK"):
    versions[package] = subprocess.check_output(
        ["julia", f"--project={os.environ['ENV_DIR']}", "-e", f"using {package}; print(pkgversion({package}))"],
        text=True,
    ).strip()
manifest = {
    "status": "ok",
    "all_residual_converged": all(row["converged"] for row in rows),
    "cell": "ising-2d-onsager--peps",
    "size": int(cell["params"]["chi_env"]),
    "route": "fixed-tensor single-layer CTMRG",
    "software": versions,
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "settings": spec["settings"],
    "provenance": spec["provenance"],
    "observations": rows,
}
with open(os.path.join(output_dir, "manifest.json"), "w") as handle:
    json.dump(manifest, handle, indent=2, sort_keys=True, allow_nan=False)
    handle.write("\n")
PY

echo "PROGRESS stage=manifest_ready path=$OUTPUT_DIR/manifest.json"
