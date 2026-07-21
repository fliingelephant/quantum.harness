#!/bin/bash
# Frontier attempt: push L beyond 12 to locate where the exponential sign wall
# breaks control. Larger L -> lower <sign>, so we scan beta=4,5,6 with extra
# statistics and let build_result decide if the beta-extrapolation still lands
# on -2/3 within a usable error.
set -euo pipefail
cd "$(dirname "$0")"
MPIEXEC="$HOME/.julia/bin/mpiexecjl"
NRANK=10
export AKLT_GAUGE=1 AKLT_BINSIZE=5000 AKLT_RUNTIME="02:00:00"
mkdir -p prod

run_one () {
  local L="$1" betas="$2" sweeps="$3" therm="$4"
  export AKLT_LS="$L" AKLT_BETAS="$betas" AKLT_SWEEPS="$sweeps" AKLT_THERM="$therm"
  export AKLT_OUTPUT_PREFIX="prod/aklt_hi_L${L}"
  rm -rf "prod/aklt_hi_L${L}.data" "prod/aklt_hi_L${L}.results.json"
  echo "=== LADDER L=$L betas=$betas sweeps=$sweeps  $(date +%H:%M:%S) ==="
  SECONDS=0
  "$MPIEXEC" -n "$NRANK" julia --project=sse-env aklt_sse.jl run > "prod/aklt_hi_L${L}.log" 2>&1
  echo "  compute wall_s=$SECONDS  ranks=$NRANK  core_s=$((SECONDS*NRANK))"
  julia --project=sse-env extract_results.jl "prod/aklt_hi_L${L}"
}

run_one 14 "4,5,6" 30000000 2000000
run_one 16 "4,5"   30000000 2000000
echo "=== FRONTIER DONE $(date +%H:%M:%S) ==="
