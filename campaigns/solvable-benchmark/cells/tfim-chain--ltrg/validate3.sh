#!/usr/bin/env bash
# validate3.sh — precision ladder: how deep can the transfer-matrix power
# iteration go before the energy estimator loses precision? All L values below
# are >> xi_T=64 at beta=32, so all are thermodynamic; the spread vs L isolates
# the squaring-depth precision error. Reference: L=1024 (depth 9, known good).
# tau=0.02, Dc=150 fixed (identical evolution across L). 2 BLAS threads/point.
set -uo pipefail
SLUG="tfim-chain--ltrg"; CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"; SCRIPT="${CELL_ROOT}/tfim_ltrg.jl"
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
RUN="${1:?run}"; OUT_DIR="/hpc2hdd/home/hzhou361/quantum.harness/results/${RUN}"
RUN_DIR="${CELL_ROOT}/runs/${RUN}"; mkdir -p "${OUT_DIR}" "${RUN_DIR}"
echo "PROGRESS stage=v3-start $(date -u +%FT%TZ)"
declare -a PIDS=()
# L : depth(log2(L/2))  -> 2048:10 8192:12 16384:13 65536:15 262144:17 1048576:19 16777216:23 1073741824:29
for L in 2048 8192 16384 65536 262144 1048576 16777216 1073741824; do
  PD="${RUN_DIR}/L${L}"; mkdir -p "${PD}"
  ( OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 \
      julia -t 2 --project="${ENV_DIR}" "${SCRIPT}" \
        --L "${L}" --beta 32 --taus 0.02 --dcs 150 --cutoff 1e-12 \
        --output "${PD}/rung.json" --grid "${PD}/grid.csv" > "${PD}/log.txt" 2>&1
    echo "PROGRESS done L=${L} rc=$?" ) &
  PIDS+=("$!")
done
for p in "${PIDS[@]}"; do wait "$p"; done
C="${OUT_DIR}/v3_grid.csv"; H=0; : > "$C"
for L in 2048 8192 16384 65536 262144 1048576 16777216 1073741824; do
  G="${RUN_DIR}/L${L}/grid.csv"; [[ -f "$G" ]] || continue
  [[ "$H" -eq 0 ]] && { head -1 "$G" > "$C"; H=1; }; tail -n +2 "$G" >> "$C"
done
echo "--- v3_grid.csv ---"; cat "$C"
echo "FINAL stage=v3 output=${C} $(date -u +%FT%TZ)"
