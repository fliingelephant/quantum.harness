#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
PARTITION="${2:?partition required}"
WALLTIME="${3:?walltime required}"
CPUS="${4:?cpus required}"

CELL_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$CELL_DIR/../../../.." && pwd)"
SPEC="$REPO/results/$RUN/run_spec.json"
[[ -f "$SPEC" ]]

CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--vmc"
REMOTE_RESULTS="/hpc2hdd/home/hzhou361/quantum.harness/results/$RUN"
SCRIPTS_PAYLOAD="$(tar -czf - -C "$CELL_DIR" hubbard_vmc.py hubbard-1d-lieb-wu--vmc-run.sh hubbard-1d-lieb-wu--vmc-pyproject.toml | base64 | tr -d '\n')"
SPEC_PAYLOAD="$(base64 < "$SPEC" | tr -d '\n')"
REMOTE_COMMAND="mkdir -p '$CELL_ROOT' '$REMOTE_RESULTS'; exec >\"$CELL_ROOT/job-\${SLURM_JOB_ID}.out\" 2>&1; echo '$SCRIPTS_PAYLOAD' | base64 -d | tar -xzf - -C '$CELL_ROOT'; echo '$SPEC_PAYLOAD' | base64 -d > '$REMOTE_RESULTS/run_spec.json'; export HARNESS_RUN_SPEC='$REMOTE_RESULTS/run_spec.json'; exec bash '$CELL_ROOT/hubbard-1d-lieb-wu--vmc-run.sh'"
printf -v WRAPPED '%q' "$REMOTE_COMMAND"

cd "$REPO"
scripts/harness_slurm.sh submit \
  --script "--wrap=$WRAPPED" \
  --partition "$PARTITION" \
  --time "$WALLTIME" \
  --cpus "$CPUS" \
  --extra "--job-name=hubbard-vmc-${RUN##*-} --output=/dev/null"
