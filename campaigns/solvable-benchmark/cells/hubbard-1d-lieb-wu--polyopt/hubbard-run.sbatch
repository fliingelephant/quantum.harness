#!/bin/bash
#SBATCH --job-name=hub-polyopt
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--polyopt/job-%j.out
set -euo pipefail

# ==== per-run parameters (edit + re-ship before each submit) ==================
export HUBBARD_RUN="${HUBBARD_RUN:-hubbard-L6-U4-d2-val}"
export HUBBARD_L="${HUBBARD_L:-6}"
export HUBBARD_U="${HUBBARD_U:-4.0}"
export HUBBARD_T="${HUBBARD_T:-1.0}"
export HUBBARD_ORDER="${HUBBARD_ORDER:-2}"
export HUBBARD_REFINEMENTS="${HUBBARD_REFINEMENTS:-0}"
export HUBBARD_CS="${HUBBARD_CS:-MF}"
export HUBBARD_TS="${HUBBARD_TS:-MMD}"
export HUBBARD_ORACLE_E0="${HUBBARD_ORACLE_E0:--0.5737293678984545}"   # thermodynamic e0(U=4)
export HUBBARD_ORACLE_ED="${HUBBARD_ORACLE_ED:--0.6114510298121615}"   # finite-L ED e/site (L=6,U=4)
# ============================================================================

REPO_ROOT="/hpc2hdd/home/hzhou361/quantum.harness"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--polyopt"
ENV_ROOT="${CELL_ROOT}/env"
RESULT_ROOT="${REPO_ROOT}/results/${HUBBARD_RUN}"
JOB_LOG="${CELL_ROOT}/job-${SLURM_JOB_ID}.out"
JULIA_CMD=("${CELL_ROOT}/julia-1.12.6/bin/julia")   # cell-local Julia 1.12.6 (NCTSSoS needs >=1.12)

mkdir -p "${ENV_ROOT}" "${RESULT_ROOT}/env"
trap 'cp "${JOB_LOG}" "${RESULT_ROOT}/job.out" 2>/dev/null || true' EXIT

export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"   # cell-private package depot
export JULIA_NUM_THREADS=1
export JULIA_NUM_PRECOMPILE_TASKS="${SLURM_CPUS_PER_TASK:-4}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-4}"
export PYTHONUNBUFFERED=1
export HUBBARD_OUTPUT_JSON="${RESULT_ROOT}/manifest.json"

echo "PROGRESS phase=job-start run=${HUBBARD_RUN} L=${HUBBARD_L} U=${HUBBARD_U} order=${HUBBARD_ORDER} cpus=${SLURM_CPUS_PER_TASK:-?} node=${SLURMD_NODENAME:-?}"

# --- cell-private environment: install NCTSSoS(main)+Clarabel once, else reuse ---
if [[ ! -f "${ENV_ROOT}/Manifest.toml" ]] || ! grep -q 'NCTSSoS' "${ENV_ROOT}/Manifest.toml"; then
    echo "PROGRESS phase=environment-install project=${ENV_ROOT}"
    "${JULIA_CMD[@]}" --project="${ENV_ROOT}" -e \
        'using Pkg; Pkg.add(PackageSpec(url="https://github.com/QuantumSOS/NCTSSoS.jl", rev="main")); Pkg.add(["Clarabel","JSON","JuMP"]); Pkg.precompile()'
else
    echo "PROGRESS phase=environment-reuse project=${ENV_ROOT}"   # already installed+precompiled; artifacts cached in depot
fi
echo "PROGRESS phase=environment-ready project=${ENV_ROOT}"
cp "${ENV_ROOT}/Project.toml"  "${RESULT_ROOT}/env/Project.toml"  2>/dev/null || true
cp "${ENV_ROOT}/Manifest.toml" "${RESULT_ROOT}/env/Manifest.toml" 2>/dev/null || true

# --- run the solver ---
"${JULIA_CMD[@]}" --project="${ENV_ROOT}" "${CELL_ROOT}/hubbard_polyopt.jl"

cp "${CELL_ROOT}/hubbard_polyopt.jl" "${RESULT_ROOT}/hubbard_polyopt.jl"
cp "${CELL_ROOT}/hubbard-run.sbatch" "${RESULT_ROOT}/hubbard-run.sbatch" 2>/dev/null || true
echo "PROGRESS phase=run-complete run=${HUBBARD_RUN} job=${SLURM_JOB_ID}"
