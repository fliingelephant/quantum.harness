#!/usr/bin/env python3
"""plot_ladder.py — visual evidence for toric-code x polyopt.

Left:  certified e0 per-qubit lower bound rel_err vs system size (expected flat at
       the Clarabel residual ~1e-8 — the commuting-stabilizer hierarchy is exact at
       order 2 for every size).
Right: SDP cost (assembly + solve wall) vs qubits — the actual frontier driver.

Reads result.json in this dir. Writes ladder.png / ladder.pdf.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
res = json.load(open(os.path.join(HERE, "result.json")))
runs = sorted([r for r in res["runs"] if r.get("value") is not None], key=lambda r: r["size"])
n = [r["qubits"] for r in runs]
rel = [max(r["rel_err"], 1e-16) for r in runs]
cost = [(r.get("assembly_s") or 0) + (r.get("solve_wall_s") or 0) for r in runs]
Ls = [r["size"] for r in runs]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

ax1.semilogy(n, rel, "o-", color="#2166ac", lw=1.8, ms=7)
ax1.axhline(1e-8, ls="--", color="grey", lw=1, label="Clarabel tol ~1e-8")
ax1.set_xlabel("qubits  n = 2L²")
ax1.set_ylabel("rel_err  |e₀_lb − (−1)| / 1")
ax1.set_title("Certified e₀/qubit lower bound vs exact −1")
ax1.set_ylim(1e-12, 1e-4)
for L, x, y in zip(Ls, n, rel):
    ax1.annotate(f"L={L}", (x, y), textcoords="offset points", xytext=(0, 8), fontsize=7, ha="center")
ax1.legend(fontsize=8)
ax1.grid(True, which="both", alpha=0.3)

ax2.loglog(n, cost, "s-", color="#b2182b", lw=1.8, ms=7)
ax2.set_xlabel("qubits  n = 2L²")
ax2.set_ylabel("assembly + solve wall (s)")
ax2.set_title("SDP cost vs size (the frontier driver)")
for L, x, y in zip(Ls, n, cost):
    ax2.annotate(f"L={L}", (x, y), textcoords="offset points", xytext=(0, 8), fontsize=7, ha="center")
ax2.grid(True, which="both", alpha=0.3)

fig.suptitle("toric-code × polyopt — moment-SOHS (NPA) order 2, Pauli, CS(MF)+TS(MMD), Clarabel",
             fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(os.path.join(HERE, "ladder.png"), dpi=140)
fig.savefig(os.path.join(HERE, "ladder.pdf"))
print("wrote ladder.png / ladder.pdf")
