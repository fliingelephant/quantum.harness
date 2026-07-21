#!/bin/bash
#SBATCH -J lmg-mf-smoke
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/lmg--mf/smoke-%j.out
# Validation ladder + cluster-rate measurement for lmg--mf.
# Resource flags (-p/-c/-t) are supplied by harness_slurm.sh at submit time.
set -e
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
export NUMBA_CACHE_DIR=/hpc2hdd/home/hzhou361/harness-runs/lmg--mf/.numba_cache
cd /hpc2hdd/home/hzhou361/harness-runs/lmg--mf
PY=.venv/bin/python
echo "=== lmg-mf smoke start $(date -u +%FT%TZ) on $(hostname) cpus=${SLURM_CPUS_PER_TASK} ==="
# bug gate: Sturm == eigh_tridiagonal (oracle tool) + explicit N-spin SCF == single-site
$PY lmg_mf_bench.py --N 1000000   --explicit --explicit-chunk 500000 --cross-check --out m_1e6.json
$PY lmg_mf_bench.py --N 100000000 --explicit --explicit-chunk 50000000 --cross-check --out m_1e8.json
# cluster-rate measurement at scale (past the int32 stebz wall; Sturm only)
$PY lmg_mf_bench.py --N 1000000000 --out m_1e9.json
echo "=== lmg-mf smoke done $(date -u +%FT%TZ) ==="
