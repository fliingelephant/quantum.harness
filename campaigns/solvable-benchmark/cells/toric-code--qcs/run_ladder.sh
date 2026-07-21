#!/bin/bash
# Reusable ladder runner: runs toric_qcs.py --mode run for each L passed as an
# argument, writing an incremental per-L manifest (results/run-L<L>.json) BEFORE
# moving to the next rung, so a walltime kill / OOM at the top still leaves every
# completed rung banked. Observable: e0_per_qubit (oracle -1, exact). L values are
# given on the command line (recorded in run.log) so one script serves probe +
# frontier.
set -uo pipefail
CELL_ROOT=/hpc2hdd/home/hzhou361/harness-runs/toric-code--qcs
export PATH="$HOME/.local/bin:$PATH"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export PYTHONUNBUFFERED=1
cd "$CELL_ROOT"
mkdir -p results
PY=./.venv/bin/python
echo "HOST=$(hostname) CPUS=${SLURM_CPUS_PER_TASK:-1} JOB=${SLURM_JOB_ID:-none} START=$(date -Is) LVALS=$*"
$PY -c "import stim,tensorcircuit as tc,numpy; print('versions stim',stim.__version__,'tc',tc.__version__,'numpy',numpy.__version__)"
for L in "$@"; do
  echo "=== L=$L START $(date -Is) ==="
  /usr/bin/time -v $PY toric_qcs.py --L "$L" --mode run --progress-every 150000 \
      --out "results/run-L$L.json" 2>&1 \
      | stdbuf -oL grep --line-buffered -E "^#|^RESULT|^    \[|Maximum resident|Elapsed \(wall|MemoryError|Killed|Error" \
      || echo "L=$L NONZERO rc=${PIPESTATUS[0]}"
  echo "=== L=$L END $(date -Is) ==="
done
echo "ALL DONE $(date -Is)"
