#!/bin/bash
# AKLT lean calibration: L=16,18 (solve, full) — matrix-build parallel scaling
# to size the frontier + confirm e0=-2L/3 at scale. Short/small for backfill.
#SBATCH -J aklt-cal
set -uo pipefail
REMOTE=/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--ed
cd "$REMOTE"
PY="$REMOTE/quspin-env/bin/python"
T="${SLURM_CPUS_PER_TASK:-16}"
export OMP_NUM_THREADS=$T MKL_NUM_THREADS=$T OPENBLAS_NUM_THREADS=$T NUMEXPR_NUM_THREADS=$T
export PYTHONUNBUFFERED=1
mkdir -p out
echo "HOST=$(hostname) SLURM_CPUS=$T START=$(date -u +%FT%TZ)"
for L in 16 18; do
  OUT="out/cal_L${L}_full.tsv"
  echo "=== RUN L=$L solve full threads=$T $(date -u +%FT%TZ) ==="
  $PY aklt_ed_quspin.py "$L" "$OUT" solve full 3 || echo "RUN-FAILED L=$L"
  [ -f "$OUT" ] && { echo "--- $OUT ---"; cat "$OUT"; echo; }
done
echo "ALL-CAL-DONE END=$(date -u +%FT%TZ)"
