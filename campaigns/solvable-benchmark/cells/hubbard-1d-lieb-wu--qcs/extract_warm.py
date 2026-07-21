#!/usr/bin/env python3
"""Extract per-depth best angles from a fetched manifest -> warm.json for the
next (larger-L) submission. Usage: extract_warm.py <manifest.json> <out.json> [L]"""
import json
import sys

manifest = json.load(open(sys.argv[1]))
out = sys.argv[2]
pick_L = int(sys.argv[3]) if len(sys.argv) > 3 else None
blocks = manifest["per_L"]
block = next(b for b in reversed(blocks) if pick_L is None or b["L"] == pick_L)
warm = {}
for r in block["records"]:
    d = r["depth"]
    if d not in warm or r["energy_per_site"] < warm[d][0]:
        warm[d] = (r["energy_per_site"], r["angles"])
json.dump({str(d): a for d, (e, a) in warm.items()}, open(out, "w"), indent=1)
print(f"warm from L={block['L']}: depths {sorted(warm)} -> {out}")
