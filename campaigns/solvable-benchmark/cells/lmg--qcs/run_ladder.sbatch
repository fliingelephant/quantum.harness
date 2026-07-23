#!/usr/bin/env bash
#SBATCH --job-name=lmg-qcs-ladder
#SBATCH --output=results/ladder/slurm-%j.out
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --mem=56G
#
# lmg--qcs Job A: validation ladder.
#   1. tcng bug gate  - full 2^N TensorCircuit-NG statevector == collective Dicke engine (N=8,10,12)
#   2. p=2 VQE warm chain 1e3 -> 1e7 (cold multi-start at 1e3, then warm re-optimization per decade)
#   3. theta-only depth-1 rung at 1e8 (the mean-field-exact branch that owns the frontier)
# Every rung records value vs the exact collective-block oracle (rel_err) in its own manifest,
# written incrementally so a late failure loses at most one rung.
# Submit via scripts/harness_slurm.sh from the cell workdir (this file's directory).
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
echo "== node $(hostname) start $(date -Is)"

# --- environment (idempotent) ---
if command -v uv >/dev/null 2>&1; then UV=uv; elif [ -x "$HOME/.local/bin/uv" ]; then UV="$HOME/.local/bin/uv"; else UV=""; fi
if [ ! -x .venv/bin/python ]; then
  if [ -n "$UV" ]; then "$UV" venv .venv --python 3.12; else python3 -m venv .venv; fi
fi
if [ -n "$UV" ]; then
  "$UV" pip install --python .venv/bin/python --index-url https://pypi.tuna.tsinghua.edu.cn/simple -q numpy scipy tensorcircuit-ng
else
  .venv/bin/pip install --index-url https://pypi.tuna.tsinghua.edu.cn/simple -q numpy scipy tensorcircuit-ng
fi
export LMG_ORACLE_DIR="$PWD/oracle"
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-8}
PY=.venv/bin/python
R=results/ladder
mkdir -p "$R"
$PY -c "import numpy, scipy, tensorcircuit; print('env ok:', numpy.__version__, scipy.__version__, tensorcircuit.__version__)"

set +e   # compute steps: each rung's manifest survives a later failure
echo "== bug gate $(date -Is)"
$PY -u lmg_qcs.py --engine tcng --p 2 --ladder 8,10,12 --maxiter 2500 --outdir $R --tag buggate
echo "== cold rung 1e3 $(date -Is)"
$PY -u lmg_qcs.py --p 2 --ladder 1000 --maxiter 2500 --outdir $R --tag ladder
echo "== warm rungs 1e4,1e5 $(date -Is)"
$PY -u lmg_qcs.py --p 2 --ladder 10000,100000 --warm-from $R/ladder-N1000.json --maxiter 1200 --warm-restarts 3 --opt-max 1e6 --outdir $R --tag ladder
echo "== warm rung 1e6 $(date -Is)"
$PY -u lmg_qcs.py --p 2 --ladder 1000000 --warm-from $R/ladder-N100000.json --maxiter 300 --warm-restarts 2 --opt-max 1e7 --outdir $R --tag ladder
echo "== warm rung 1e7 $(date -Is)"
$PY -u lmg_qcs.py --p 2 --ladder 10000000 --warm-from $R/ladder-N1000000.json --maxiter 40 --warm-restarts 1 --opt-max 1e8 --outdir $R --tag ladder
echo "== theta-only rung 1e8 $(date -Is)"
$PY -u lmg_qcs.py --p 2 --ladder 100000000 --theta-only --outdir $R --tag ladder
echo "== done $(date -Is)"
