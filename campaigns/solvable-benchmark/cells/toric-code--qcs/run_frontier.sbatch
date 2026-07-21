#!/bin/bash
#SBATCH -J toric-qcs-frontier
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/toric-code--qcs/frontier-%j.out
bash /hpc2hdd/home/hzhou361/harness-runs/toric-code--qcs/run_ladder.sh 544
