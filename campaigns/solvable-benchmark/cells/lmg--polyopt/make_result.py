#!/usr/bin/env python3
"""Join fetched lmg--polyopt JSONL bounds with oracle values -> runs[] rows.

Oracle provenance per N:
  8, 100, 1e4, 1e6 : oracle.py exact collective block (eigh_tridiagonal)
  1e8              : oracle.py exact (109 s local; below the scipy int32 wall ~5.37e8)
  1e9              : lmg--ed frontier value (z-basis vs x-basis Sturm, bit-identical)
  1e12             : exact 1/N law e0(N) = -0.3125 - c/N, c = 0.06698730 (validated
                     against oracle.py N=1e4..1e8 and ED N=1e9; 1/N^2 term ~1e-21)
"""
import json, sys

ORACLE = {
    8e0:  -0.3251294836111238,
    1e2:  -0.3131789918192032,
    1e4:  -0.3125066996231558,
    1e6:  -0.3125000669873874,
    1e8:  -0.3125000006698730,
    1e9:  -0.3125000000669874,
    1e10: -0.3125000000066987,   # 1/N law, c = (2-sqrt(3))/4
    1e11: -0.3125000000006699,   # 1/N law
    1e12: -0.3125000000000670,   # 1/N law
}

def rows(jsonl_path, slurm_job, core_h):
    out = []
    for line in open(jsonl_path):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        N = float(r["N"])
        orc = ORACLE[N]
        lb = r["lb"]
        out.append({
            "size": int(N),
            "order": r["order"],
            "observable": "e0_per_spin (certified lower bound)",
            "value": lb,
            "oracle": orc,
            "rel_err": abs(lb - orc) / abs(orc),
            "sandwich_valid": bool(lb <= orc + 1e-13),
            "tol": r["tol"],
            "maxblock": r["maxblock"],
            "wall_s": r["wall_s"],
            "slurm_job": slurm_job,
            "core_h": core_h,
        })
    return out

if __name__ == "__main__":
    allrows = []
    for spec in sys.argv[1:]:
        path, job, core_h = spec.split(",")
        allrows += rows(path, int(job), float(core_h))
    print(json.dumps(allrows, indent=1))
