#!/bin/bash
#SBATCH -J toric-qcs-probe
#SBATCH -o /hpc2hdd/home/hzhou361/harness-runs/toric-code--qcs/probe-%j.out
bash /hpc2hdd/home/hzhou361/harness-runs/toric-code--qcs/run_ladder.sh 256 384
