#!/usr/bin/env bash
#SBATCH --output=results/tfim-chain--mps/accounting-%j.slurm.log
#SBATCH --error=results/tfim-chain--mps/accounting-%j.slurm.log
set -euo pipefail

REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
SLUG="tfim-chain--mps"
JOB_IDS="$(paste -sd, "${REMOTE_REPO}/scripts/${SLUG}-jobids.txt")"
OUT_DIR="${REMOTE_REPO}/results/${SLUG}"

mkdir -p "${OUT_DIR}"
sacct -X -j "${JOB_IDS}" \
  --format=JobIDRaw,State,ExitCode,Partition,AllocCPUS,ElapsedRaw,CPUTimeRaw,Submit,Start,End \
  --parsable2 > "${OUT_DIR}/sacct.tsv"
printf 'PROGRESS accounting jobs=%s output=%s\n' "${JOB_IDS}" "${OUT_DIR}/sacct.tsv"
