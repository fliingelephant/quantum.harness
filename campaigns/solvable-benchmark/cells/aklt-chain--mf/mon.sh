#!/usr/bin/env bash
# Background monitor: poll job until it leaves the queue, log transitions + progress.
JOB="$1"; LOG="$2"; MAXCHECKS="${3:-90}"
for i in $(seq 1 "$MAXCHECKS"); do
   st=$(ssh hpc2 "/opt/slurm/bin/squeue -j $JOB -h -o '%T|%R'" 2>/dev/null)
  ts=$(date -Is)
  if [ -z "$st" ]; then
    echo "$ts check=$i LEFT_QUEUE" >> "$LOG"
    ssh hpc2 "tail -6 /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mf/slurm-${JOB}.out" 2>/dev/null >> "$LOG"
    echo "$ts DONE job $JOB" >> "$LOG"; exit 0
  fi
  prog=$(ssh hpc2 "grep -aE 'progress|RESULT|host=' /hpc2hdd/home/hzhou361/harness-runs/aklt-chain--mf/slurm-${JOB}.out 2>/dev/null | tail -1" 2>/dev/null)
  echo "$ts check=$i state=$st | $prog" >> "$LOG"
  sleep 18
done
echo "$(date -Is) MONITOR_TIMEOUT job $JOB still queued" >> "$LOG"
