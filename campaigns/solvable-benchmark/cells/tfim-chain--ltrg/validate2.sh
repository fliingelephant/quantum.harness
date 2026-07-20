#!/usr/bin/env bash
# validate2.sh — de-risk the thermodynamic-limit (huge-L) energy estimator.
# Runs a FULL 4-point tau grid at beta=32 for L=2^40 (thermodynamic, power
# iteration) and L=1024 (finite but >> xi=64, also thermodynamic). Both must
# extrapolate (tau->0) to the exact thermodynamic thermal energy -1.27311169.
# Points run concurrently (task parallel), 2 BLAS threads each.
set -uo pipefail
SLUG="tfim-chain--ltrg"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"; SCRIPT="${CELL_ROOT}/tfim_ltrg.jl"
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
RUN="${1:?run}"; REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
OUT_DIR="${REMOTE_REPO}/results/${RUN}"; RUN_DIR="${CELL_ROOT}/runs/${RUN}"
mkdir -p "${OUT_DIR}" "${RUN_DIR}"
echo "PROGRESS stage=v2-start run=${RUN} $(date -u +%FT%TZ)"
declare -a PIDS=()
for L in 1099511627776 1024; do
  for TAU in 0.1 0.05 0.02 0.01; do
    PD="${RUN_DIR}/L${L}-tau${TAU}"; mkdir -p "${PD}"
    ( OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 \
        julia -t 2 --project="${ENV_DIR}" "${SCRIPT}" \
          --L "${L}" --beta 32 --taus "${TAU}" --dcs 150 --cutoff 1e-12 \
          --output "${PD}/rung.json" --grid "${PD}/grid.csv" > "${PD}/log.txt" 2>&1
      echo "PROGRESS done L=${L} tau=${TAU} rc=$?" ) &
    PIDS+=("$!")
  done
done
for p in "${PIDS[@]}"; do wait "$p"; done
# combine
C="${OUT_DIR}/v2_grid.csv"; H=0; : > "$C"
for L in 1099511627776 1024; do for TAU in 0.1 0.05 0.02 0.01; do
  G="${RUN_DIR}/L${L}-tau${TAU}/grid.csv"; [[ -f "$G" ]] || continue
  [[ "$H" -eq 0 ]] && { head -1 "$G" > "$C"; H=1; }
  tail -n +2 "$G" >> "$C"
done; done
echo "--- v2_grid.csv ---"; cat "$C"
echo "FINAL stage=v2 output=${C} $(date -u +%FT%TZ)"
