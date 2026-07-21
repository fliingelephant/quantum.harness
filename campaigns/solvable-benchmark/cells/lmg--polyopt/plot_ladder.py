#!/usr/bin/env python3
"""lmg--polyopt ladder plot: certified-bound rel_err vs N (cluster runs).

Reads val.jsonl + frontier.jsonl (cluster outputs), joins with the oracle table in
make_result.py, plots rel_err vs N on log-log with the 1.39/N law, marks the
order-3 point and the solver-floor ceiling. Output: lmg_polyopt_ladder.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from make_result import ORACLE

HERE = Path(__file__).parent
recs = []
for f in ("val.jsonl", "frontier.jsonl", "ext.jsonl"):
    p = HERE / f
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                recs.append(json.loads(line))

def relerr(r):
    return abs(r["lb"] - ORACLE[r["N"]]) / abs(ORACLE[r["N"]])

seen = set()
pts2, pts3, sat = [], [], []
for r in recs:
    key = (r["N"], r["order"])
    if key in seen:
        continue
    seen.add(key)
    valid = r["lb"] <= ORACLE[r["N"]] + 1e-13
    if r["order"] == 3:
        pts3.append((r["N"], relerr(r)))
    elif valid:
        pts2.append((r["N"], relerr(r)))
    else:
        sat.append((r["N"], relerr(r)))
pts2.sort()

fig, ax = plt.subplots(figsize=(6.4, 4.4))
xs, ys = zip(*pts2)
ax.loglog(xs, ys, "o-", color="#1f77b4",
          label="order 2, rigorous sandwich (lb ≤ e₀)")
if sat:
    ax.loglog(*zip(*sat), "o", mfc="white", mec="#1f77b4",
              label="residual-saturated (bound property lost)")
if pts3:
    ax.loglog(*zip(*pts3), "s", color="#d62728", ms=8, label="order 3")
Ns = [8, 1e12]
ax.loglog(Ns, [1.385 / n for n in Ns], "--", color="gray", lw=1,
          label="1.39/N (relaxation gap)")
ax.axhline(1e-12, color="k", ls=":", lw=0.8)
ax.text(2e1, 1.4e-12, "Clarabel float64 residual floor", fontsize=8, va="bottom")
ax.set_xlabel("system size N (spins)")
ax.set_ylabel(r"rel. err of certified bound  |E$_{lb}$/N $-$ e$_0$| / |e$_0$|")
ax.set_title("LMG × polyopt: bound tightens as 1/N — rigorous frontier N = 10$^{11}$")
ax.legend(fontsize=8, loc="upper right")
ax.grid(True, which="both", alpha=0.25)
fig.tight_layout()
fig.savefig(HERE / "lmg_polyopt_ladder.png", dpi=160)
print("wrote", HERE / "lmg_polyopt_ladder.png")
