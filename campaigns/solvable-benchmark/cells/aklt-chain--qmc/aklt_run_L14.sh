#!/bin/bash
#SBATCH --job-name=aklt-qmc-L14
# Supervisor-approved R11 remediation re-run: the L=14 sign-wall frontier probe,
# previously executed locally (deviation), re-run on hpc2 with IDENTICAL physics
# parameters (same beta ladder, sweeps, therm, binsize, gauge; Carlo default
# per-run seeding policy). Submitted via scripts/harness_slurm.sh only.
set -euo pipefail

CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--qmc"
ENV_ROOT="${CELL_ROOT}/env"
RUN_ROOT="${CELL_ROOT}/runs/${SLURM_JOB_ID}"
RESULT_ROOT="${CELL_ROOT}/results/${SLURM_JOB_ID}"
JULIA_BIN="${HOME}/.juliaup/bin/julia"

export JULIAUP_SKIP_SELF_UPDATE=1          # hpc2 login-node gotcha (brief)
export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
export JULIA_NUM_THREADS=1
export PYTHONUNBUFFERED=1

# Frontier physics parameters — byte-identical to local run_frontier.sh run_one 14:
export AKLT_LS="14"
export AKLT_BETAS="4,5,6"
export AKLT_SWEEPS=30000000
export AKLT_THERM=2000000
export AKLT_BINSIZE=5000
export AKLT_GAUGE=1

mkdir -p "${ENV_ROOT}" "${RUN_ROOT}" "${RESULT_ROOT}"
cp "${CELL_ROOT}/Project.toml" "${ENV_ROOT}/Project.toml"

echo "PROGRESS env-start job=${SLURM_JOB_ID} Ls=${AKLT_LS} betas=${AKLT_BETAS} node=${SLURMD_NODENAME:-?} ranks=${SLURM_CPUS_PER_TASK}"
"${JULIA_BIN}" --project="${ENV_ROOT}" -e 'using Pkg; Pkg.add(["Carlo","StochasticSeriesExpansion","DataFrames","JSON","Measurements","MPI"]); Pkg.precompile()'

MPIEXEC="${JULIA_DEPOT_PATH}/bin/mpiexecjl"
if [[ ! -x "${MPIEXEC}" ]]; then
    "${JULIA_BIN}" --project="${ENV_ROOT}" -e 'using MPI; MPI.install_mpiexecjl()'
fi

export AKLT_OUTPUT_PREFIX="${RUN_ROOT}/aklt_sse"
export AKLT_RUNTIME="01:10:00"             # Carlo internal cap < sbatch wall

echo "PROGRESS mpi-start ranks=${SLURM_CPUS_PER_TASK} sweeps=${AKLT_SWEEPS} therm=${AKLT_THERM}"
SECONDS=0
"${MPIEXEC}" -n "${SLURM_CPUS_PER_TASK}" "${JULIA_BIN}" --project="${ENV_ROOT}" \
    "${CELL_ROOT}/aklt_sse.jl" run
echo "PROGRESS mpi-done wall_s=${SECONDS}"

"${JULIA_BIN}" --project="${ENV_ROOT}" "${CELL_ROOT}/extract_results.jl" "${AKLT_OUTPUT_PREFIX}"

cp "${AKLT_OUTPUT_PREFIX}.results.json" "${RESULT_ROOT}/aklt_sse.results.json"
cp "${AKLT_OUTPUT_PREFIX}.summary.json" "${RESULT_ROOT}/aklt_sse.summary.json"
cp "${CELL_ROOT}/aklt_run_L14.sh" "${RESULT_ROOT}/aklt_run_L14.sh"
cp "${ENV_ROOT}/Manifest.toml" "${RESULT_ROOT}/Manifest.toml" 2>/dev/null || true
cat > "${RESULT_ROOT}/manifest.json" <<EOF
{"cell":"aklt-chain--qmc","job":"${SLURM_JOB_ID}","Ls":"${AKLT_LS}","betas":"${AKLT_BETAS}",
 "sweeps":${AKLT_SWEEPS},"ranks":${SLURM_CPUS_PER_TASK},"wall_s":${SECONDS},"status":"ok"}
EOF
echo "PROGRESS run-complete job=${SLURM_JOB_ID} wall_s=${SECONDS} result=${RESULT_ROOT}"
