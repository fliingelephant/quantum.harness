#!/bin/bash
# One-shot login-node depot bootstrap for the R11 remediation re-run (the cell's
# original remote depot was deleted after the first fetch, per the brief). This
# replicates the original setup: cell-private JULIA_DEPOT_PATH + env instantiate
# so the sbatch jobs' in-job Pkg.add is a fast no-op. Light login-node use only
# (downloads + capped precompile), same as the original session's setup.
set -euo pipefail

CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--qmc"
JULIA_BIN="${HOME}/.juliaup/bin/julia"
[[ -x "${JULIA_BIN}" ]] || { echo "FATAL: ${JULIA_BIN} missing"; exit 1; }

export JULIAUP_SKIP_SELF_UPDATE=1
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
export JULIA_NUM_THREADS=1
export JULIA_NUM_PRECOMPILE_TASKS=4        # login-node etiquette

mkdir -p "${CELL_ROOT}/env"
cp "${CELL_ROOT}/Project.toml" "${CELL_ROOT}/env/Project.toml"

echo "BOOTSTRAP pkg-add start $(date +%H:%M:%S)"
"${JULIA_BIN}" --project="${CELL_ROOT}/env" -e \
  'using Pkg; Pkg.add(["Carlo","StochasticSeriesExpansion","DataFrames","JSON","Measurements","MPI"]); Pkg.precompile()'
echo "BOOTSTRAP pkg-add done $(date +%H:%M:%S)"

"${JULIA_BIN}" --project="${CELL_ROOT}/env" -e 'using MPI; MPI.install_mpiexecjl(destdir=joinpath(ENV["JULIA_DEPOT_PATH"],"bin"))'
ls -la "${JULIA_DEPOT_PATH}/bin/mpiexecjl"
echo "BOOTSTRAP COMPLETE $(date +%H:%M:%S)"
