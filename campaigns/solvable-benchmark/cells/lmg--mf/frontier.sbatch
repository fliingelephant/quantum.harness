#!/bin/bash
#SBATCH -J lmg-mf-front
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/lmg--mf/front-%j.out
# Frontier run for lmg--mf: single-site Weiss MF + streaming explicit N-spin Weiss SCF
# + exact collective-block Sturm reference, at N=2.5e10.  Resource flags (-p/-c/-t)
# come from harness_slurm.sh.  The lowest-eigenvalue Sturm bisection is inherently
# sequential (single core); memory is O(chunk) so no big-memory node is needed.
set -e
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMBA_CACHE_DIR=/hpc2hdd/home/hzhou361/harness-runs/lmg--mf/.numba_cache
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--mf
echo "=== lmg-mf frontier start $(date -u +%FT%TZ) on $(hostname) cpus=${SLURM_CPUS_PER_TASK} ==="
.venv/bin/python lmg_mf_bench.py --N 25000000000 --explicit-stream --explicit-chunk 50000000 --out m_front.json
echo "=== lmg-mf frontier done $(date -u +%FT%TZ) ==="
