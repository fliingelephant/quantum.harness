#!/usr/bin/env bash
#SBATCH --job-name=hub-mps-smoke-resume
#SBATCH --output=/dev/null
#SBATCH --error=/dev/null

# End-to-end validation of the checkpoint/resume machinery at D=8 (cheap):
#   phase 1: maxiter=25 -> exits 3 (unconverged), checkpoint written (periodic at
#            iter 20 + final save).
#   phase 2: --init from that checkpoint, maxiter=500 -> must converge (exit 0)
#            to the same fixed point as the banked scratch D=8 run
#            (e0 = -0.56934583139600115, bnorm <= 1e-10).
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"

SLUG="hubbard-1d-lieb-wu--mps"
CELL_ROOT="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
OUT="results/${SLUG}/smoke-resume"
CKPT="${CELL_ROOT}/ckpt-smoke-d8.bin"
mkdir -p "${OUT}"
rm -f "${CKPT}" "${CKPT}.tmp"
: > "${OUT}/progress.log"
exec > >(tee -a "${OUT}/progress.log") 2>&1

export JULIA_DEPOT_PATH="${CELL_ROOT}/depot"
export JULIA_NUM_THREADS=1
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-4}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-4}"

echo "PHASE1 interrupted run (maxiter=25, expect exit 3, checkpoint written)"
set +e
HUBBARD_MAXITER=25 stdbuf -oL julia --project="${CELL_ROOT}/env" "scripts/${SLUG}-hubbard_mps.jl" \
  --D 8 --output "${OUT}/phase1.json" --checkpoint "${CKPT}"
S1="$?"
set -e
[[ "${S1}" -eq 3 && -f "${CKPT}" ]] || { echo "SMOKE-FAIL phase1 status=${S1} ckpt=$([[ -f ${CKPT} ]] && echo yes || echo no)"; exit 1; }

echo "PHASE2 resume to convergence (expect exit 0)"
HUBBARD_MAXITER=500 stdbuf -oL julia --project="${CELL_ROOT}/env" "scripts/${SLUG}-hubbard_mps.jl" \
  --D 8 --output "${OUT}/phase2.json" --checkpoint "${CKPT}" --init "${CKPT}"
echo "SMOKE-OK"
