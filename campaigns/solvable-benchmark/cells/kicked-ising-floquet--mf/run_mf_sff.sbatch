#!/bin/bash
#SBATCH -J kif-mf-sff
#SBATCH -c 64
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--mf/slurm-%j.out
# Cell: kicked-ising-floquet x mf. Weiss mean-field spectral form factor.
# Submitted via scripts/harness_slurm.sh (partition/time/cpus passed on the CLI).
set -euo pipefail
export PYTHONUNBUFFERED=1
RD=/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--mf
cd "$RD"
echo "host=$(hostname) cores=$(nproc) start=$(date -Is)"
./venv/bin/python mf_sff.py \
    --tmax 5 \
    --nsamp-g 2e10 \
    --nreal-prod 1e7 \
    --Lvals 8,10,16,20,30,50,80,120,200,300,512,760 \
    --Lprod 8,10,14,20,28,40,56,80,100 \
    --cores 64 \
    --seed 7 \
    --out "$RD/manifest.json"
echo "end=$(date -Is)"
