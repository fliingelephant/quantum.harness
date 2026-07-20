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
OUTPUT_DIR="results/${RUN_NAME}/cells/${CELL_ID}"

mkdir -p "$ENV_DIR" "$DEPOT_DIR" "$OUTPUT_DIR"
echo "PROGRESS stage=env_start env=$ENV_DIR"
cp "scripts/hubbard-1d-lieb-wu--ed_Project.toml" "$ENV_DIR/Project.toml"
export JULIA_DEPOT_PATH="$DEPOT_DIR"
export PYTHONUNBUFFERED=1

julia --project="$ENV_DIR" -e 'using Pkg; Pkg.instantiate(); Pkg.precompile()'
cp "$ENV_DIR/Project.toml" "$OUTPUT_DIR/Project.toml"
cp "$ENV_DIR/Manifest.toml" "$OUTPUT_DIR/Manifest.toml"
echo "PROGRESS stage=env_ready julia=$(julia --version)"

readarray -t PARAMS < <(python3 - "$RUN_SPEC" "$TASK_ID" <<'PY'
import json
import sys

cell = json.load(open(sys.argv[1]))["cells"][int(sys.argv[2]) - 1]
params = cell["params"]
for key in ("mode", "L", "momentum", "parity"):
    print(params.get(key, ""))
PY
)
MODE="${PARAMS[0]}"
L="${PARAMS[1]}"
MOMENTUM="${PARAMS[2]}"
PARITY="${PARAMS[3]}"

run_julia() {
    local threads="$1"
    shift
    env JULIA_NUM_THREADS="$threads" OMP_NUM_THREADS="$threads" OPENBLAS_NUM_THREADS=1 \
        julia --project="$ENV_DIR" "scripts/hubbard-1d-lieb-wu--ed_hubbard_ed_symmetry.jl" "$@"
}

set +e
if [[ "$MODE" == "validate" ]]; then
    run_julia "${SLURM_CPUS_PER_TASK:-1}" validate "$OUTPUT_DIR/validation.tsv" &
elif [[ "$MODE" == "scale" ]]; then
    (
        for THREADS in 8 16 32 64; do
            echo "PROGRESS stage=scale_threads_start threads=$THREADS"
            run_julia "$THREADS" scale "$L" "$MOMENTUM" "$PARITY" "$OUTPUT_DIR/scale-${THREADS}.tsv"
        done
    ) &
else
    run_julia "${SLURM_CPUS_PER_TASK:-1}" target "$L" "$MOMENTUM" "$PARITY" "$OUTPUT_DIR/observables.tsv" &
fi
JULIA_PID=$!
while kill -0 "$JULIA_PID" 2>/dev/null; do
    if [[ "$MODE" == "scale" ]]; then
        CPU_TICKS=""
        RSS_KB=""
    else
        TRACK_PID="$(pgrep -P "$JULIA_PID" | head -1 || true)"
        TRACK_PID="${TRACK_PID:-$JULIA_PID}"
        CPU_TICKS="$(awk '{print $14+$15}' "/proc/${TRACK_PID}/stat" 2>/dev/null || true)"
        RSS_KB="$(awk '/VmRSS/{print $2}' "/proc/${TRACK_PID}/status" 2>/dev/null || true)"
    fi
    echo "PROGRESS stage=heartbeat mode=$MODE L=$L pid=$JULIA_PID cpu_ticks=${CPU_TICKS:-unavailable} rss_kb=${RSS_KB:-unavailable}"
    sleep 30
done
wait "$JULIA_PID"
JULIA_STATUS=$?
set -e
if [[ "$JULIA_STATUS" -ne 0 ]]; then
    echo "PROGRESS stage=julia_failed mode=$MODE L=$L exit=$JULIA_STATUS"
    exit "$JULIA_STATUS"
fi

python3 - "$OUTPUT_DIR" "$MODE" "$L" "$MOMENTUM" "$PARITY" <<'PY'
import csv
import glob
import json
import os
import sys

output_dir, mode, size, momentum, parity = sys.argv[1:]
manifest = {
    "status": "ok",
    "cell": "hubbard-1d-lieb-wu--ed",
    "mode": mode,
    "L": int(size) if size else None,
    "momentum": int(momentum) if momentum else None,
    "parity": int(parity) if parity else None,
    "hamiltonian": "-sum_<i,sigma>(c†_i,sigma c_(i+1),sigma+h.c.) + U sum_i n_i,up n_i,down",
    "t": 1.0,
    "U": 4.0,
    "boundary": "PBC",
    "sector": "N_up=N_down=L/2; translation resolved; reflection parity resolved for target",
    "route": "matrix-free Lanczos ground-state eigenpair",
    "software": "XDiag.jl v0.5.0",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "oracle_e0_thermodynamic": -0.5737293678984545,
}
if mode == "validate":
    with open(os.path.join(output_dir, "validation.tsv"), newline="") as handle:
        manifest["validation"] = list(csv.DictReader(handle, delimiter="\t"))
elif mode == "scale":
    rows = []
    for path in sorted(glob.glob(os.path.join(output_dir, "scale-*.tsv"))):
        with open(path, newline="") as handle:
            rows.append(next(csv.DictReader(handle, delimiter="\t")))
    manifest["scaling"] = rows
else:
    with open(os.path.join(output_dir, "observables.tsv"), newline="") as handle:
        manifest["observation"] = next(csv.DictReader(handle, delimiter="\t"))
with open(os.path.join(output_dir, "manifest.json"), "w") as handle:
    json.dump(manifest, handle, indent=2, sort_keys=True)
    handle.write("\n")
PY

echo "PROGRESS stage=manifest_ready path=$OUTPUT_DIR/manifest.json"
