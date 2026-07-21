#!/bin/bash
#SBATCH --job-name=aklt-polyopt
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--polyopt/job-%j.out
set -euo pipefail

# Params baked in (harness_slurm.sh submit --export=ALL can't inject custom vars,
# so each run is a self-contained sbatch — edit these two lines per run):
RUN="aklt-frontier"                                   # run tag -> results/<RUN>/
L_LIST="32768,65536,131072"                             # comma-separated sizes
export AKLT_ORDER="2"
export AKLT_CS="MMD"
export AKLT_TS="MMD"
export AKLT_PBC="1"
export AKLT_BONDCUBIC="0"

CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--polyopt"
ENV_ROOT="${CELL_ROOT}/env"
RESULT_ROOT="${CELL_ROOT}/results/${RUN}"
JOB_LOG="${CELL_ROOT}/job-${SLURM_JOB_ID}.out"
JULIA=("${CELL_ROOT}/julia-1.12.6/bin/julia")   # cell-local Julia 1.12.6 (no juliaup self-update)

mkdir -p "${ENV_ROOT}" "${RESULT_ROOT}/env"
trap 'cp "${JOB_LOG}" "${RESULT_ROOT}/job.out" 2>/dev/null || true' EXIT

export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"    # cell-private package depot
export JULIAUP_SKIP_SELF_UPDATE=1
export JULIA_NUM_THREADS=1
export JULIA_NUM_PRECOMPILE_TASKS="${SLURM_CPUS_PER_TASK:-4}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-4}"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-4}"
export PYTHONUNBUFFERED=1

echo "PROGRESS phase=job-start run=${RUN} L_list=${L_LIST} order=${AKLT_ORDER} cs=${AKLT_CS} ts=${AKLT_TS} bondcubic=${AKLT_BONDCUBIC} cpus=${SLURM_CPUS_PER_TASK:-?} node=${SLURMD_NODENAME:-?}"

# cell-private environment: install NCTSSoS(main)+Clarabel once, else reuse warm depot.
if [[ ! -f "${ENV_ROOT}/Manifest.toml" ]] || ! grep -q 'NCTSSoS' "${ENV_ROOT}/Manifest.toml"; then
    echo "PROGRESS phase=environment-install project=${ENV_ROOT}"
    "${JULIA[@]}" --project="${ENV_ROOT}" -e 'using Pkg; Pkg.add(PackageSpec(url="https://github.com/QuantumSOS/NCTSSoS.jl", rev="main")); Pkg.add(["Clarabel","JSON"]); Pkg.precompile()'
else
    echo "PROGRESS phase=environment-reuse project=${ENV_ROOT}"
fi
echo "PROGRESS phase=environment-ready project=${ENV_ROOT}"
cp "${ENV_ROOT}/Project.toml"  "${RESULT_ROOT}/env/Project.toml"  2>/dev/null || true
cp "${ENV_ROOT}/Manifest.toml" "${RESULT_ROOT}/env/Manifest.toml" 2>/dev/null || true
cp "${CELL_ROOT}/aklt_polyopt.jl" "${RESULT_ROOT}/aklt_polyopt.jl" 2>/dev/null || true

for L in $(echo "${L_LIST}" | tr ',' ' '); do
    export AKLT_L="$L"
    export AKLT_OUTPUT_JSON="${RESULT_ROOT}/manifest-L${L}.json"
    echo "PROGRESS phase=size-start run=${RUN} L=${L}"
    "${JULIA[@]}" --project="${ENV_ROOT}" "${CELL_ROOT}/aklt_polyopt.jl" || echo "PROGRESS phase=size-failed run=${RUN} L=${L} rc=$?"
done
echo "PROGRESS phase=run-complete run=${RUN} job=${SLURM_JOB_ID}"
