#!/bin/bash
#SBATCH -J kif_mps_front
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--mps/frontier-%j.out
# Largest size: Route-B exact K(t)=Tr[T2^L] over a ladder incl. L->infinity
# (= BKP 2t-1 to machine precision); Route-A direct MPO-trace MC cross-check at a
# large finite L, parallel over cores (1 BLAS thread/proc to avoid oversubscription).
set -eo pipefail
cd /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--mps
export PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
.venv/bin/python sff_kicked_ising.py frontier --mc-L 2048 --nreal 100000 \
    --procs ${SLURM_CPUS_PER_TASK:-64} --seed 7 --out frontier_out.json
echo "SCRIPT_EXIT=$?"
