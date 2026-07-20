#!/usr/bin/env bash
set -euo pipefail

RUN="${1:?run id required}"
THREADS_CSV="${2:-1,2,4,8,16,32,64}"

SLUG="tfim-chain--ltrg"
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"
OUT_DIR="${REMOTE_REPO}/results/${RUN}"

mkdir -p "${OUT_DIR}"
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
printf 'threads,elapsed_s\n' > "${OUT_DIR}/core-scaling.csv"

IFS=',' read -r -a THREAD_COUNTS <<< "${THREADS_CSV}"
for THREADS in "${THREAD_COUNTS[@]}"; do
  POINT_DIR="${CELL_ROOT}/runs/${RUN}/threads-${THREADS}"
  mkdir -p "${POINT_DIR}"
  START_NS="$(date +%s%N)"
  OPENBLAS_NUM_THREADS="${THREADS}" \
  MKL_NUM_THREADS="${THREADS}" \
  julia -t "${THREADS}" --project="${ENV_DIR}" "${CELL_ROOT}/tfim_ltrg.jl" \
    --L 16 \
    --beta 32 \
    --taus 0.05 \
    --dcs 150 \
    --cutoff 1e-12 \
    --output "${POINT_DIR}/rung.json" \
    --grid "${POINT_DIR}/grid.csv"
  END_NS="$(date +%s%N)"
  ELAPSED="$(awk -v start="${START_NS}" -v stop="${END_NS}" 'BEGIN { printf "%.6f", (stop - start) / 1000000000 }')"
  printf '%s,%s\n' "${THREADS}" "${ELAPSED}" | tee -a "${OUT_DIR}/core-scaling.csv"
  printf 'PROGRESS stage=core-benchmark threads=%s elapsed_s=%s\n' "${THREADS}" "${ELAPSED}"
done

cp "${ENV_DIR}/Project.toml" "${OUT_DIR}/Project.toml"
cp "${ENV_DIR}/Manifest.toml" "${OUT_DIR}/Manifest.toml"
printf 'FINAL stage=core-benchmark output=%s\n' "${OUT_DIR}/core-scaling.csv"
