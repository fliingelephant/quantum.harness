#!/usr/bin/env bash
#SBATCH --job-name=hub-mps-thread-probe
#SBATCH --output=/dev/null
#SBATCH --error=/dev/null

# Thread-scaling probe: D=256, maxiter=20 (deliberately does NOT converge — pure
# timing). Runs one fresh julia process per BLAS-thread setting inside a single
# allocation (submit with --cpus 32). Per-iteration time is read JIT-free from the
# iter-10 -> iter-20 slope of the wall_s field the script now prints. Exit 3
# (maxiter hit without convergence) is the EXPECTED outcome of each inner run.
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"

SLUG="hubbard-1d-lieb-wu--mps"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
ENV_DIR="${CELL_ROOT}/env"
OUT_ROOT="results/${SLUG}/thread-probe"
JULIA_SOURCE="scripts/${SLUG}-hubbard_mps.jl"

mkdir -p "${OUT_ROOT}"
: > "${OUT_ROOT}/progress.log"
exec > >(tee -a "${OUT_ROOT}/progress.log") 2>&1

export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
export JULIA_NUM_THREADS=1
export HUBBARD_MAXITER=20
export HUBBARD_SEED_OFFSET=100000

printf 'PROGRESS stage=thread-probe-start job=%s node=%s started=%s\n' \
  "${SLURM_JOB_ID:-unknown}" "$(hostname)" "$(date -u +%Y-%m-%dT%H:%M:%SZ)"

for THREADS in 4 8 16 32; do
  export SLURM_CPUS_PER_TASK="${THREADS}"
  export OPENBLAS_NUM_THREADS="${THREADS}"
  export MKL_NUM_THREADS="${THREADS}"
  printf 'PROGRESS stage=thread-probe-run threads=%s ts=%s\n' \
    "${THREADS}" "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  set +e
  stdbuf -oL julia --project="${ENV_DIR}" "${JULIA_SOURCE}" \
    --D 256 --output "${OUT_ROOT}/threads-${THREADS}.json"
  STATUS="$?"
  set -e
  [[ "${STATUS}" -eq 3 ]] || { echo "UNEXPECTED exit ${STATUS} at threads=${THREADS}"; exit "${STATUS}"; }
done

printf 'PROGRESS stage=thread-probe-finished ended=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
