#!/bin/bash
# Local 10-rank MPI production ladder for the AKLT-chain SSE-QMC benchmark.
# High-statistics beta scan per L (beta=4..7) with large bins for honest error
# bars, enabling a beta->infinity extrapolation E(beta)=E0+A*exp(-beta*gap) that
# removes the thermal bias. The frontier is sign-limited, not compute-limited.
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

run_one 8  "4,5,6,7" 10000000 1000000
run_one 10 "4,5,6,7" 10000000 1000000
run_one 12 "4,5,6,7" 10000000 1000000
echo "=== HI-STAT LADDER DONE $(date +%H:%M:%S) ==="
