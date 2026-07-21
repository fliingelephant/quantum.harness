#!/usr/bin/env bash
# submit_toric.sh — generate a per-run sbatch for the toric-code × polyopt cell with
# parameters baked in, ship it + the solver to the remote cell dir, and submit via
# scripts/harness_slurm.sh.  Cluster specifics come from the hpc2 profile.
#
# Usage: submit_toric.sh RUN L_LIST ORDER PARTITION WALL CPUS [CS=MF] [TS=MMD] [REFINE=0]
#   L_LIST is one size (e.g. 3) or a comma list (e.g. 6,10,16,24,32) swept in one job,
#   each writing results/<RUN>/manifest-L<L>.json.  Env install runs once (first job),
#   then the cell-local depot is reused.
set -euo pipefail

RUN="${1:?run id required}"
L_LIST="${2:?L (or comma-list) required}"
ORDER="${3:?order required}"
PART="${4:?partition required}"
WALL="${5:?walltime required}"
CPUS="${6:?cpus required}"
CS="${7:-MF}"
TS="${8:-MMD}"
REFINE="${9:-0}"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/toric-code--polyopt"
REPO_ROOT="/hpc2hdd/home/hzhou361/quantum.harness"
GENDIR="${HARNESS_GENDIR:-/private/tmp/claude-501/-Users-zhou-workflow-quantum-harness/3f8b9194-3c39-4d33-8b0b-1ed39992f6c0/scratchpad/gen}"
mkdir -p "$GENDIR"
SBATCH="$GENDIR/${RUN}.sbatch"

cat > "$SBATCH" <<EOF
#!/bin/bash
#SBATCH --job-name=toric-${RUN}
#SBATCH -o ${CELL_ROOT}/job-%j.out
set -euo pipefail

export TORIC_ORDER="${ORDER}"
export TORIC_REFINEMENTS="${REFINE}"
export TORIC_CS="${CS}"
export TORIC_TS="${TS}"

REPO_ROOT="${REPO_ROOT}"
CELL_ROOT="${CELL_ROOT}"
ENV_ROOT="\${CELL_ROOT}/env"
RESULT_ROOT="\${REPO_ROOT}/results/${RUN}"
JOB_LOG="\${CELL_ROOT}/job-\${SLURM_JOB_ID}.out"
JULIA_CMD=("\${CELL_ROOT}/julia-1.12.6/bin/julia")   # cell-local Julia 1.12.6 (avoids juliaup self-update hang)

mkdir -p "\${ENV_ROOT}" "\${RESULT_ROOT}/env"
trap 'cp "\${JOB_LOG}" "\${RESULT_ROOT}/job.out" 2>/dev/null || true' EXIT

export JULIA_DEPOT_PATH="\${CELL_ROOT}/depot"        # cell-private package depot
export JULIAUP_SKIP_SELF_UPDATE=1
export JULIA_NUM_THREADS=1
export JULIA_NUM_PRECOMPILE_TASKS="\${SLURM_CPUS_PER_TASK:-4}"
export OPENBLAS_NUM_THREADS="\${SLURM_CPUS_PER_TASK:-4}"
export OMP_NUM_THREADS="\${SLURM_CPUS_PER_TASK:-4}"
export PYTHONUNBUFFERED=1

echo "PROGRESS phase=job-start run=${RUN} L_list=${L_LIST} order=${ORDER} cs=${CS} ts=${TS} cpus=\${SLURM_CPUS_PER_TASK:-?} node=\${SLURMD_NODENAME:-?}"

# --- cell-private environment: install NCTSSoS(main)+Clarabel once, else reuse ---
if [[ ! -f "\${ENV_ROOT}/Manifest.toml" ]] || ! grep -q 'NCTSSoS' "\${ENV_ROOT}/Manifest.toml"; then
    echo "PROGRESS phase=environment-install project=\${ENV_ROOT}"
    "\${JULIA_CMD[@]}" --project="\${ENV_ROOT}" -e \
        'using Pkg; Pkg.add(PackageSpec(url="https://github.com/QuantumSOS/NCTSSoS.jl", rev="main")); Pkg.add(["Clarabel","JSON","JuMP"]); Pkg.precompile()'
else
    echo "PROGRESS phase=environment-reuse project=\${ENV_ROOT}"
fi
echo "PROGRESS phase=environment-ready project=\${ENV_ROOT}"
cp "\${ENV_ROOT}/Project.toml"  "\${RESULT_ROOT}/env/Project.toml"  2>/dev/null || true
cp "\${ENV_ROOT}/Manifest.toml" "\${RESULT_ROOT}/env/Manifest.toml" 2>/dev/null || true
cp "\${CELL_ROOT}/toric_polyopt.jl" "\${RESULT_ROOT}/toric_polyopt.jl" 2>/dev/null || true

# --- sweep the requested size(s), reusing the warm depot; one manifest per L ---
# Fail-fast: a hard failure at one size is a code bug — larger sizes fail identically,
# so break instead of burning their (much longer) assembly phases.
for L in \$(echo "${L_LIST}" | tr ',' ' '); do
    export TORIC_L="\$L"
    export TORIC_OUTPUT_JSON="\${RESULT_ROOT}/manifest-L\${L}.json"
    echo "PROGRESS phase=size-start run=${RUN} L=\${L}"
    "\${JULIA_CMD[@]}" --project="\${ENV_ROOT}" "\${CELL_ROOT}/toric_polyopt.jl" || { echo "PROGRESS phase=size-failed run=${RUN} L=\${L} rc=\$?"; break; }
done
echo "PROGRESS phase=run-complete run=${RUN} job=\${SLURM_JOB_ID}"
EOF

echo "generated $SBATCH"
rsync -az "$HERE/toric_polyopt.jl" "$SBATCH" "hpc2:${CELL_ROOT}/"
export HARNESS_PROFILE_FILE="$REPO/skills/using-slurm/profiles/hpc2.toml"
( cd "$REPO" && bash scripts/harness_slurm.sh submit \
    --script "${CELL_ROOT}/${RUN}.sbatch" --partition "$PART" --time "$WALL" --cpus "$CPUS" )
