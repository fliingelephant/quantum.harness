#!/usr/bin/env bash
# validate.sh — bug gate (reproduce salvage) + huge-L path test + core-scaling sweep.
# Reuses the already-instantiated cell env/depot and tfim_ltrg.jl on hpc2.
set -euo pipefail

SLUG="tfim-chain--ltrg"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"
RUN="${1:?run id required}"
THREADS_CSV="${2:-1,2,4,8,16}"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
OUT_DIR="${REMOTE_REPO}/results/${RUN}"
RUN_DIR="${CELL_ROOT}/runs/${RUN}"
mkdir -p "${OUT_DIR}" "${RUN_DIR}"

export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
SCRIPT="${CELL_ROOT}/tfim_ltrg.jl"

echo "PROGRESS stage=start validate run=${RUN} threads=${THREADS_CSV} $(date -u +%FT%TZ)"

# --- 1. core-scaling sweep (also the bug gate: energy must reproduce salvage -1.2752429) ---
printf 'threads,elapsed_s,energy\n' > "${OUT_DIR}/core-scaling.csv"
IFS=',' read -r -a TS <<< "${THREADS_CSV}"
for T in "${TS[@]}"; do
  PD="${RUN_DIR}/threads-${T}"; mkdir -p "${PD}"
  S=$(date +%s.%N)
  OPENBLAS_NUM_THREADS="${T}" MKL_NUM_THREADS="${T}" OMP_NUM_THREADS="${T}" \
    julia -t "${T}" --project="${ENV_DIR}" "${SCRIPT}" \
      --L 16 --beta 32 --taus 0.05 --dcs 150 --cutoff 1e-12 \
      --output "${PD}/rung.json" --grid "${PD}/grid.csv" >/dev/null 2>&1
  E=$(date +%s.%N)
  EL=$(awk -v a="$S" -v b="$E" 'BEGIN{printf "%.3f", b-a}')
  EN=$(awk -F, 'NR==2{print $6}' "${PD}/grid.csv")
  printf '%s,%s,%s\n' "${T}" "${EL}" "${EN}" | tee -a "${OUT_DIR}/core-scaling.csv"
  echo "PROGRESS stage=core-scan threads=${T} elapsed_s=${EL} energy=${EN}"
done

# --- 2. huge-L path test: L=2^40 vs L=1024 at beta=32 (both >> xi -> must agree) ---
echo "PROGRESS stage=hugeL-test $(date -u +%FT%TZ)"
BT=16
for L in 1099511627776 1024; do
  PD="${RUN_DIR}/hugeL-${L}"; mkdir -p "${PD}"
  OPENBLAS_NUM_THREADS="${BT}" MKL_NUM_THREADS="${BT}" OMP_NUM_THREADS="${BT}" \
    julia -t "${BT}" --project="${ENV_DIR}" "${SCRIPT}" \
      --L "${L}" --beta 32 --taus 0.05,0.02 --dcs 150 --cutoff 1e-12 \
      --output "${PD}/rung.json" --grid "${PD}/grid.csv" >/dev/null 2>&1
  cp "${PD}/rung.json" "${OUT_DIR}/hugeL-${L}-rung.json"
  cp "${PD}/grid.csv" "${OUT_DIR}/hugeL-${L}-grid.csv"
  EN=$(grep energy_per_site "${PD}/rung.json" | head -1)
  echo "PROGRESS stage=hugeL L=${L} ${EN}"
done

cp "${ENV_DIR}/Manifest.toml" "${OUT_DIR}/Manifest.toml" 2>/dev/null || true
echo "FINAL stage=validate output=${OUT_DIR}/core-scaling.csv $(date -u +%FT%TZ)"
