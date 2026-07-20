#!/usr/bin/env bash
set -euo pipefail

REMOTE_ROOT="/hpc2hdd/home/hzhou361/harness-runs"
CELL_SLUG="ising-2d-onsager--qcs"
TARGET="${REMOTE_ROOT}/${CELL_SLUG}"

[[ "$TARGET" == "/hpc2hdd/home/hzhou361/harness-runs/ising-2d-onsager--qcs" ]]
ssh -o BatchMode=yes hpc2 "test -d '$TARGET' && rm -rf -- '$TARGET'"
ssh -o BatchMode=yes hpc2 "test ! -e '$TARGET'"
printf 'CLEANUP_OK target=%s\n' "$TARGET"
