#!/bin/bash
#SBATCH --job-name=hub-mps-clean
#SBATCH --partition=debug
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=00:05:00
#SBATCH --output=/dev/null
#SBATCH --error=/dev/null

set -euo pipefail
SLUG="hubbard-1d-lieb-wu--mps"
TARGET="/hpc2hdd/home/hzhou361/harness-runs/${SLUG}"
EXPECTED="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--mps"
OUT_DIR="/hpc2hdd/home/hzhou361/quantum.harness/results/${SLUG}/cleanup"
[[ "${TARGET}" == "${EXPECTED}" ]]
mkdir -p "${OUT_DIR}"
rm -rf -- "${TARGET}"
printf '{"cleanup_job":"%s","removed":"%s","completed":"%s"}\n' \
  "${SLURM_JOB_ID}" "${TARGET}" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "${OUT_DIR}/cleanup.json"
