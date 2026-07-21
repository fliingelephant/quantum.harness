#!/bin/bash
# Fresh authoritative sacct pull for every slurm job this cell ever submitted
# (attempts 1-3 + close pass). Writes sacct-close.psv next to this script.
set -euo pipefail
cd "$(dirname "$0")"
JOBS=10007933,10007938,10007941,10007943,10007946,10007952,10007982,10015168,10015182,10023456,10024039,10024040,10024059
ssh hpc2 "bash -lc '/opt/slurm/bin/sacct -j $JOBS -X -n -P \
  --format=JobIDRaw,State,ExitCode,AllocCPUS,ElapsedRaw,CPUTimeRAW,Submit,Start,End,Partition'" \
  > sacct-close.psv
cat sacct-close.psv
python3 - <<'PY'
total = 0
for line in open("sacct-close.psv"):
    f = line.strip().split("|")
    if len(f) < 6 or not f[5].isdigit():
        continue
    total += int(f[5])
print(f"TOTAL CPUTimeRAW = {total} s = {total/3600:.6f} core-h (fuse 200)")
PY
