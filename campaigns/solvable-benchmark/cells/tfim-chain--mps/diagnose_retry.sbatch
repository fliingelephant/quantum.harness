#!/usr/bin/env bash
#SBATCH --output=results/tfim-chain--mps/diagnose-%j.slurm.log
#SBATCH --error=results/tfim-chain--mps/diagnose-%j.slurm.log
set -euo pipefail

REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
OUT_DIR="${REMOTE_REPO}/results/tfim-chain--mps"
mkdir -p "${OUT_DIR}/slurm-logs"
sacct -X -j 10006387,10007331 \
  --format=JobIDRaw,State,ExitCode,Partition,AllocCPUS,ElapsedRaw,CPUTimeRaw,Submit,Start,End \
  --parsable2 > "${OUT_DIR}/retry-sacct.tsv"
for job in 10006387 10007331; do
  if [[ -f "${REMOTE_REPO}/slurm-${job}.out" ]]; then
    mv "${REMOTE_REPO}/slurm-${job}.out" "${OUT_DIR}/slurm-logs/"
  fi
done
printf 'PROGRESS diagnostic jobs=10006387,10007331\n'

