#!/usr/bin/env python3
"""Emit a self-contained hpc2 sbatch script for one kicked-ising-floquet ED run.

Each run is one explicit, auditable sbatch file (partition/cpus/walltime + the
kernel invocation baked in).  Submitted via scripts/harness_slurm.sh.
"""
import argparse

TEMPLATE = """#!/bin/bash
#SBATCH -p {partition}
#SBATCH -c {cpus}
#SBATCH -t {walltime}
#SBATCH -o {cell}/out/{tag}-%j.out
set -euo pipefail
CELL={cell}
REPO={repo}
export NUMBA_NUM_THREADS={cpus}
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMBA_CACHE_DIR=$CELL/numba_cache
mkdir -p $CELL/out $CELL/numba_cache
echo "[sbatch] host=$(hostname) partition={partition} cpus=$SLURM_CPUS_PER_TASK tag={tag} start=$(date -Is)"
srun --unbuffered $CELL/.venv/bin/python $REPO/scripts/kicked_ising_floquet_ed_sff.py \\
    --L {L} --nreal {nreal} --tmax {tmax} --seed {seed} --b {bval} \\
    --nthreads $SLURM_CPUS_PER_TASK --label {tag} \\
    --out $CELL/out/{tag}.json
echo "[sbatch] end=$(date -Is)"
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--partition", default="i64m512u")
    ap.add_argument("--cpus", type=int, default=64)
    ap.add_argument("--walltime", default="03:00:00")
    ap.add_argument("--L", type=int, required=True)
    ap.add_argument("--nreal", type=int, required=True)
    ap.add_argument("--tmax", type=int, default=5)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--bval", default="pi/4")
    ap.add_argument("--cell", default="/hpc2hdd/home/hzhou361/harness-runs/kicked-ising-floquet--ed")
    ap.add_argument("--repo", default="/hpc2hdd/home/hzhou361/quantum.harness")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    txt = TEMPLATE.format(partition=a.partition, cpus=a.cpus, walltime=a.walltime,
                          tag=a.tag, cell=a.cell, repo=a.repo, L=a.L, nreal=a.nreal,
                          tmax=a.tmax, seed=a.seed, bval=a.bval)
    with open(a.out, "w") as f:
        f.write(txt)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
