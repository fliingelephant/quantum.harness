#!/bin/bash
#SBATCH --job-name=hub-mps-acct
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
REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
JOB_IDS="${REMOTE_REPO}/scripts/${SLUG}-jobids.txt"
OUT_DIR="${REMOTE_REPO}/results/${SLUG}/accounting"
mkdir -p "${OUT_DIR}"
IDS="$(paste -sd, "${JOB_IDS}")"
sacct -X -j "${IDS}" --format=JobIDRaw,State,ExitCode,CPUTimeRaw,ElapsedRaw,Submit,Start,End,Partition -P > "${OUT_DIR}/sacct.tsv"
printf '{"collector_job":"%s","collected":"%s"}\n' \
  "${SLURM_JOB_ID}" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "${OUT_DIR}/collector.json"
