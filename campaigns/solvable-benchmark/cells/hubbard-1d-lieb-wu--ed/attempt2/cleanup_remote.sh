#!/bin/bash
set -euo pipefail

TARGET="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--ed"
case "$TARGET" in
    /hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--ed) ;;
    *) echo "refusing unexpected cleanup target: $TARGET" >&2; exit 2 ;;
esac
echo "PROGRESS stage=cleanup_start target=$TARGET"
rm -rf "$TARGET"
if [[ -e "$TARGET" ]]; then
    echo "cleanup verification failed: $TARGET still exists" >&2
    exit 1
fi
echo "PROGRESS stage=cleanup_complete target=$TARGET removed=true"

