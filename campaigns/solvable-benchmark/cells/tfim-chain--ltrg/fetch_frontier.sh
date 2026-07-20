#!/usr/bin/env bash
# fetch_frontier.sh — pull the frontier run back from hpc2, build a combined
# grid CSV (robust to a mid-run kill), and print the headline aggregation.
#
# Handles two completion modes:
#   (a) job finished cleanly  -> run_frontier.sh already wrote combined_grid.csv
#   (b) job hit the 3h wall   -> no combine step ran; reconstruct from per-point
#       grid.csv (a finished point's grid.csv has a data row; header-only = 195B).
set -uo pipefail

REMOTE=hpc2
RRUN=/hpc2hdd/home/hzhou361/harness-runs/tfim-chain--ltrg/runs/tfim-ltrg-frontier-b512
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${HERE}/harness-runs-r2/frontier-b512"
mkdir -p "${DEST}"

echo "== rsync ${REMOTE}:${RRUN} -> ${DEST}"
rsync -az --exclude='depot' --exclude='env' "${REMOTE}:${RRUN}/" "${DEST}/"

COMBINED="${DEST}/combined_local.csv"
SRC="${DEST}/combined_grid.csv"
if [[ -s "${SRC}" ]] && [[ "$(wc -l < "${SRC}")" -ge 2 ]]; then
  echo "== using job-side combined_grid.csv ($(($(wc -l < "${SRC}")-1)) rows)"
  cp "${SRC}" "${COMBINED}"
else
  echo "== combined_grid.csv missing/empty -> reconstruct from per-point grids"
  : > "${COMBINED}"; HDR=0
  for g in "${DEST}"/tau*/grid.csv; do
    [[ -f "${g}" ]] || continue
    [[ "$(wc -l < "${g}")" -ge 2 ]] || { echo "   skip (header-only): ${g}"; continue; }
    if [[ "${HDR}" -eq 0 ]]; then head -1 "${g}" > "${COMBINED}"; HDR=1; fi
    tail -n +2 "${g}" >> "${COMBINED}"
  done
  echo "== reconstructed $(($(wc -l < "${COMBINED}")-1)) rows"
fi

echo "== rows:"; cat "${COMBINED}"
echo "== aggregate (headline Dc=150):"
python3 "${HERE}/aggregate_frontier.py" "${COMBINED}" 150
