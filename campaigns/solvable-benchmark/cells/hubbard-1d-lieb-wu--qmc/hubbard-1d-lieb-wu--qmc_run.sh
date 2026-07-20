#!/bin/bash
set -euo pipefail

CELL_SLUG="hubbard-1d-lieb-wu--qmc"
REMOTE_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${CELL_SLUG}"
ENV_DIR="${REMOTE_ROOT}/env"
DOWNLOAD_DIR="${ENV_DIR}/downloads"
PACKAGE_DIR="${ENV_DIR}/cpmc-lab"
RUN_SPEC="${HARNESS_RUN_SPEC:?HARNESS_RUN_SPEC is required}"
TASK_ID="${SLURM_ARRAY_TASK_ID:-1}"
RUN_NAME="$(basename "$(dirname "$RUN_SPEC")")"
CELL_ID="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["cell_id"])' "$RUN_SPEC" "$TASK_ID")"
CONFIG_REL="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["cells"][int(sys.argv[2])-1]["params"]["config"])' "$RUN_SPEC" "$TASK_ID")"
OUTPUT_DIR="$(pwd)/results/${RUN_NAME}/cells/${CELL_ID}"
CONFIG_PATH="$(pwd)/${CONFIG_REL}"

mkdir -p "$DOWNLOAD_DIR" "$PACKAGE_DIR" "$OUTPUT_DIR"
echo "PROGRESS stage=env_start run=${RUN_NAME} cell=${CELL_ID} env=${ENV_DIR}"

if ! command -v matlab >/dev/null 2>&1; then
    if type module >/dev/null 2>&1; then
        module load matlab >/dev/null 2>&1 || true
    fi
fi
MATLAB_BIN="$(command -v matlab 2>/dev/null || true)"
if [[ -z "$MATLAB_BIN" ]]; then
    echo "PROGRESS stage=hard_wall reason=matlab_not_found"
    exit 127
fi

TARBALL="${DOWNLOAD_DIR}/CPMC_Lab2.0.tar.gz"
if [[ ! -f "$TARBALL" ]]; then
    curl -fsSL https://cpmc-lab.wm.edu/CPMC_Lab2.0.tar.gz -o "$TARBALL"
fi
if ! find "$PACKAGE_DIR" -name CPMC_Lab.m -print -quit | grep -q .; then
    tar -xzf "$TARBALL" -C "$PACKAGE_DIR"
fi
CPMC_FILE="$(find "$PACKAGE_DIR" -name CPMC_Lab.m -print -quit)"
[[ -n "$CPMC_FILE" ]] || { echo "PROGRESS stage=hard_wall reason=CPMC_Lab_missing_after_extract"; exit 2; }
CPMC_ROOT="$(dirname "$CPMC_FILE")"
MATLAB_VERSION="$($MATLAB_BIN -batch "disp(version)" | tail -n 1 | tr -d '\r')"
TARBALL_SHA256="$(sha256sum "$TARBALL" | awk '{print $1}')"

python3 - "$OUTPUT_DIR/environment.json" "$MATLAB_VERSION" "$TARBALL_SHA256" "$CPMC_ROOT" <<'PY'
import json
import pathlib
import sys

path, matlab_version, sha256, package_root = sys.argv[1:]
payload = {
    "environment": "cell-private CPMC-Lab MATLAB environment",
    "matlab_version": matlab_version,
    "package": "CPMC-Lab 2.0",
    "package_url": "https://cpmc-lab.wm.edu/CPMC_Lab2.0.tar.gz",
    "tarball_sha256": sha256,
    "package_root_remote": package_root,
}
pathlib.Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
PY

echo "PROGRESS stage=env_ready matlab=${MATLAB_VERSION} cpmc_root=${CPMC_ROOT} sha256=${TARBALL_SHA256}"
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export HARNESS_CONFIG="$CONFIG_PATH"
export HARNESS_OUTPUT_DIR="$OUTPUT_DIR"
export HARNESS_CPMC_ROOT="$CPMC_ROOT"

set +e
"$MATLAB_BIN" -singleCompThread -batch "try; run('scripts/hubbard_1d_lieb_wu_qmc_driver.m'); catch ME; fprintf(2,'%s\\n',getReport(ME,'extended','hyperlinks','off')); exit(1); end" &
MATLAB_PID=$!
while kill -0 "$MATLAB_PID" 2>/dev/null; do
    TRACK_PID="$(pgrep -P "$MATLAB_PID" | head -n 1 || true)"
    TRACK_PID="${TRACK_PID:-$MATLAB_PID}"
    CPU_TICKS="$(awk '{print $14+$15}' "/proc/${TRACK_PID}/stat" 2>/dev/null || true)"
    RSS_KB="$(awk '/VmRSS/{print $2}' "/proc/${TRACK_PID}/status" 2>/dev/null || true)"
    echo "PROGRESS stage=heartbeat pid=${TRACK_PID} cpu_ticks=${CPU_TICKS:-unavailable} rss_kb=${RSS_KB:-unavailable}"
    sleep 30
done
wait "$MATLAB_PID"
MATLAB_STATUS=$?
set -e
if [[ "$MATLAB_STATUS" -ne 0 ]]; then
    echo "PROGRESS stage=matlab_failed exit=${MATLAB_STATUS}"
    exit "$MATLAB_STATUS"
fi

cp "$CONFIG_PATH" "$OUTPUT_DIR/config.json"
echo "PROGRESS stage=run_complete manifest=${OUTPUT_DIR}/manifest.json"
