#!/usr/bin/env bash
# run_frontier.sh — LTRG frontier at the thermodynamic limit (huge L) and low T (beta).
# Runs the (tau,Dc) grid as concurrent per-point processes (task parallelism), each
# with its own BLAS thread budget, on ONE node. Reuses the validated tfim_ltrg.jl
# unchanged (each point is a normal single-(tau,Dc) invocation). Critical path =
# the most expensive point; total core-h = sum over points of threads*wall.
set -uo pipefail

SLUG="tfim-chain--ltrg"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"
SCRIPT="${CELL_ROOT}/tfim_ltrg.jl"
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"

RUN="${1:?run id}"; L="${2:?L}"; BETA="${3:?beta}"; POINTS="${4:?points tau:dc:threads;...}"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
OUT_DIR="${REMOTE_REPO}/results/${RUN}"
RUN_DIR="${CELL_ROOT}/runs/${RUN}"
mkdir -p "${OUT_DIR}" "${RUN_DIR}"

echo "PROGRESS stage=frontier-start run=${RUN} L=${L} beta=${BETA} points=[${POINTS}] $(date -u +%FT%TZ)"
START=$(date +%s)

declare -a PIDS=() TAGS=()
IFS=';' read -r -a SPECS <<< "${POINTS}"
for SPEC in "${SPECS[@]}"; do
  TAU="${SPEC%%:*}"; REST="${SPEC#*:}"; DC="${REST%%:*}"; THR="${REST##*:}"
  TAG="tau${TAU}-dc${DC}"
  PD="${RUN_DIR}/${TAG}"; mkdir -p "${PD}"
  echo "PROGRESS stage=launch ${TAG} threads=${THR} $(date -u +%FT%TZ)"
  (
    OPENBLAS_NUM_THREADS="${THR}" MKL_NUM_THREADS="${THR}" OMP_NUM_THREADS="${THR}" \
      julia -t "${THR}" --project="${ENV_DIR}" "${SCRIPT}" \
        --L "${L}" --beta "${BETA}" --taus "${TAU}" --dcs "${DC}" --cutoff 1e-12 \
        --output "${PD}/rung.json" --grid "${PD}/grid.csv" > "${PD}/log.txt" 2>&1
    echo "PROGRESS stage=point-done ${TAG} rc=$? $(date -u +%FT%TZ)"
  ) &
  PIDS+=("$!"); TAGS+=("${TAG}")
done

RC=0
for i in "${!PIDS[@]}"; do
  wait "${PIDS[$i]}" || { echo "PROGRESS stage=point-fail ${TAGS[$i]}"; RC=1; }
done

# Combine all per-point grid rows into one CSV (header once).
COMBINED="${OUT_DIR}/combined_grid.csv"
HEADER_DONE=0
: > "${COMBINED}"
for SPEC in "${SPECS[@]}"; do
  TAU="${SPEC%%:*}"; REST="${SPEC#*:}"; DC="${REST%%:*}"
  G="${RUN_DIR}/tau${TAU}-dc${DC}/grid.csv"
  [[ -f "${G}" ]] || { echo "MISSING ${G}"; continue; }
  if [[ "${HEADER_DONE}" -eq 0 ]]; then head -1 "${G}" > "${COMBINED}"; HEADER_DONE=1; fi
  tail -n +2 "${G}" >> "${COMBINED}"
done
END=$(date +%s)
echo "PROGRESS stage=combined rows=$(($(wc -l < "${COMBINED}")-1)) wall_s=$((END-START)) rc=${RC}"
echo "--- combined_grid.csv ---"; cat "${COMBINED}"
echo "FINAL stage=frontier output=${COMBINED} wall_s=$((END-START)) $(date -u +%FT%TZ)"
exit "${RC}"
