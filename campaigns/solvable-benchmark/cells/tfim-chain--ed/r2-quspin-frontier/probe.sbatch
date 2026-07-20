#!/bin/bash
#SBATCH -J tfim-quspin-probe
# Resource flags (partition/time/cpus) supplied by harness_slurm.sh submit.
set -euo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/tfim-chain--ed
PY=./quspin-env/bin/python
echo "HOST=$(hostname) SLURM_CPUS=${SLURM_CPUS_PER_TASK:-?} START=$(date -u +%FT%TZ)"

run() {  # L threads mode outfile reps
  local L=$1 T=$2 MODE=$3 OUT=$4 REPS=$5
  export OMP_NUM_THREADS=$T MKL_NUM_THREADS=$T OPENBLAS_NUM_THREADS=$T NUMEXPR_NUM_THREADS=$T
  echo "=== RUN L=$L threads=$T mode=$MODE out=$OUT ==="
  $PY tfim_ed_quspin.py "$L" "$OUT" "$MODE" "$REPS"
  echo "--- TSV $OUT ---"; cat "$OUT"; echo
}

run 32 64 solve probe_L32_t64.tsv 5
run 32 32 probe probe_L32_t32.tsv 5
run 28 64 solve probe_L28_t64.tsv 5
echo "ALL-PROBES-DONE END=$(date -u +%FT%TZ)"
