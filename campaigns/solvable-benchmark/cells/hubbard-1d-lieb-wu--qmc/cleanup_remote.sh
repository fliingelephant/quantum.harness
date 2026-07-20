#!/bin/bash
set -euo pipefail

TARGET="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--qmc"
EXPECTED="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--qmc"
OUTPUT_DIR="results/hubbard-1d-lieb-wu--qmc-cleanup"
mkdir -p "$OUTPUT_DIR"
[[ "$TARGET" == "$EXPECTED" ]] || { echo "refusing unexpected cleanup target: $TARGET"; exit 2; }
if [[ -d "$TARGET" ]]; then
    BYTES="$(du -sb "$TARGET" | awk '{print $1}')"
    echo "PROGRESS stage=cleanup_start target=${TARGET} bytes=${BYTES}"
    rm -rf -- "$TARGET"
    [[ ! -e "$TARGET" ]] || { echo "cleanup target still exists: $TARGET"; exit 3; }
    printf '{"status":"removed","target":"%s","bytes_removed":%s}\n' "$TARGET" "$BYTES" > "$OUTPUT_DIR/cleanup.json"
else
    echo "PROGRESS stage=cleanup_already_absent target=${TARGET}"
    printf '{"status":"already_absent","target":"%s","bytes_removed":0}\n' "$TARGET" > "$OUTPUT_DIR/cleanup.json"
fi
echo "PROGRESS stage=cleanup_ready path=${OUTPUT_DIR}/cleanup.json"
