#!/usr/bin/env bash
#SBATCH --output=results/tfim-chain--mps/cleanup-%j.slurm.log
#SBATCH --error=results/tfim-chain--mps/cleanup-%j.slurm.log
set -euo pipefail

REMOTE_REPO="/hpc2hdd/home/hzhou361/quantum.harness"
OUT_DIR="${REMOTE_REPO}/results/tfim-chain--mps"

mkdir -p "${OUT_DIR}/slurm-logs"
for job in 10006164 10006185 10006260 10006269 10006281 10006297 10006317 10006387 10007331 10007335 10007401; do
  if [[ -f "${REMOTE_REPO}/slurm-${job}.out" ]]; then
    mv "${REMOTE_REPO}/slurm-${job}.out" "${OUT_DIR}/slurm-logs/"
  fi
done
rm -rf -- /hpc2hdd/home/hzhou361/harness-runs/tfim-chain--mps
printf '{"cell":"tfim-chain--mps","removed":true,"ended":"%s"}\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "${OUT_DIR}/cleanup.json"
printf 'PROGRESS cleanup cell=tfim-chain--mps removed=true\n'
