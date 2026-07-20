#!/bin/bash
set -euo pipefail

RUN_SPEC="${HARNESS_RUN_SPEC:?HARNESS_RUN_SPEC is required}"
RUN_NAME="$(basename "$(dirname "$RUN_SPEC")")"
OUTPUT_DIR="results/${RUN_NAME}/cells/cleanup"
TARGET="/hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--ed"
case "$TARGET" in
    /hpc2hdd/home/hzhou361/harness-runs/hubbard-1d-lieb-wu--ed) ;;
    *) echo "refusing unexpected cleanup target: $TARGET" >&2; exit 2 ;;
esac
mkdir -p "$OUTPUT_DIR"
echo "PROGRESS stage=cleanup_start target=$TARGET"
rm -rf "$TARGET"
if [[ -e "$TARGET" ]]; then
    echo "cleanup verification failed: $TARGET still exists" >&2
    exit 1
fi
python3 - "$OUTPUT_DIR/manifest.json" "$TARGET" <<'PY'
import json
import pathlib
import sys

pathlib.Path(sys.argv[1]).write_text(json.dumps({
    "status": "ok",
    "removed": True,
    "target": sys.argv[2],
}, indent=2, sort_keys=True) + "\n")
PY
echo "PROGRESS stage=cleanup_complete target=$TARGET removed=true"
