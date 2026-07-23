#!/usr/bin/env bash
#SBATCH --job-name=lmg-qcs-frontier
#SBATCH --output=results/frontier/slurm-%j.out
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --mem=440G
#
# lmg--qcs Job B2: frontier rung, largest size achievable.
# theta-only depth-1 circuit (measured mean-field-exact branch; rel_err ~ 0.0144/N) with the
# exact collective-block oracle at the same N.  The oracle is the binding constraint: scipy's
# LAPACK is LP64 (32-bit ints).  Job 10025511 measured the ceiling empirically: stebz's 4(N+1)
# workspace rejects N = 1e9/2e9 (f2py dims negative mod 2^32), N = 1.5e9 segfaults, and N = 5e8
# finishes stebz (~5 min) then dies creating STEIN's 5(N+1) eigenvector workspace
# (2500000005 > 2^31-1).  True limit: 5N < 2^31  =>  N <= 4.294e8.  Descend from just under it;
# a crash aborts only that python process and the loop steps down.
# Submit via scripts/harness_slurm.sh from the cell workdir (this file's directory).
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
echo "== node $(hostname) start $(date -Is)"

# --- environment (idempotent; shared with Job A) ---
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
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-48}
PY=.venv/bin/python
R=results/frontier
mkdir -p "$R"

set +e
for N in 429000000 420000000 400000000; do
  echo "== frontier attempt N=$N $(date -Is)"
  $PY -u lmg_qcs.py --p 2 --ladder $N --theta-only --outdir $R --tag frontier
  rc=$?
  if [ -f "$R/frontier-N$N.json" ]; then
    echo "== frontier SUCCESS at N=$N (rc=$rc) $(date -Is)"
    break
  fi
  echo "== attempt N=$N failed (rc=$rc); descending $(date -Is)"
done
echo "== done $(date -Is)"
