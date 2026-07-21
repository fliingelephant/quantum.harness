#!/bin/bash
# AKLT spin-1 ED frontier: L=20, full symmetry (k0,p+1,z+1 — the validated GS
# sector).  Binding cost is QuSpin's SERIAL matrix construction (~2.0 h at L=20,
# measured 78 s at L=16 x (12L.T(L)) scaling; thread-independent), so few cores
# minimizes core-h.  L=22 is bracketed infeasible (~19 h serial build >> 3 h).
# Resource flags supplied by harness_slurm.sh submit.
#SBATCH -J aklt-frontier
set -uo pipefail
REMOTE=/hpc2hdd/home/hzhou361/harness-runs/aklt-chain--ed
cd "$REMOTE"
PY="$REMOTE/quspin-env/bin/python"
T="${SLURM_CPUS_PER_TASK:-8}"
export OMP_NUM_THREADS=$T MKL_NUM_THREADS=$T OPENBLAS_NUM_THREADS=$T NUMEXPR_NUM_THREADS=$T
export PYTHONUNBUFFERED=1
mkdir -p out
echo "HOST=$(hostname) SLURM_CPUS=$T START=$(date -u +%FT%TZ)"
$PY -c 'import quspin; print("quspin", quspin.__version__)'
for L in ${AKLT_LLIST:-20}; do
  OUT="out/frontier_L${L}_full.tsv"
  echo "=== RUN L=$L solve full threads=$T $(date -u +%FT%TZ) ==="
  $PY aklt_ed_quspin.py "$L" "$OUT" solve full 3 || echo "RUN-FAILED L=$L"
  [ -f "$OUT" ] && { echo "--- $OUT ---"; cat "$OUT"; echo; }
done
echo "ALL-FRONTIER-DONE END=$(date -u +%FT%TZ)"
