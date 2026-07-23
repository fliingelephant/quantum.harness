#!/bin/bash
#SBATCH -J toric-qcs-l3
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/toric-code--qcs/l3-%j.out
bash /hpc2hdd/home/hzhou361/harness-runs/toric-code--qcs/run_ladder.sh 3
