#!/usr/bin/env python3
"""Plot LMG x MPS ladder: rel_err vs D (fixed N), rel_err vs N (fixed D), wall vs N.
Reads all run_N*_D*.json manifests in this directory."""
import glob, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = os.path.dirname(os.path.abspath(__file__))
runs = []
for f in sorted(glob.glob(os.path.join(here, "run_N*_D*.json"))):
    with open(f) as fh:
        runs.append(json.load(fh))

fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))

# panel 1: rel_err vs D at fixed N (the D-convergence)
byN = {}
for r in runs:
    byN.setdefault(r["N"], []).append(r)
for N, rs in sorted(byN.items()):
    rs = sorted(rs, key=lambda r: r["D"])
    if len(rs) >= 2:
        ax[0].plot([r["D"] for r in rs], [max(r["rel_err"], 1e-17) for r in rs],
                   "o-", label=f"N={N}")
ax[0].set_xscale("log", base=2); ax[0].set_yscale("log")
ax[0].set_xlabel("bond dimension D"); ax[0].set_ylabel("relative error vs oracle")
ax[0].set_title("D-convergence (fixed N)"); ax[0].legend(); ax[0].grid(alpha=0.3)

# panel 2: rel_err vs N at fixed D
byD = {}
for r in runs:
    byD.setdefault(r["D"], []).append(r)
for D, rs in sorted(byD.items()):
    rs = sorted(rs, key=lambda r: r["N"])
    if len(rs) >= 2:
        ax[1].plot([r["N"] for r in rs], [max(r["rel_err"], 1e-17) for r in rs],
                   "s-", label=f"D={D}")
ax[1].set_xscale("log"); ax[1].set_yscale("log")
ax[1].set_xlabel("system size N (spins)"); ax[1].set_ylabel("relative error vs oracle")
ax[1].set_title("accuracy vs size (fixed D)"); ax[1].legend(); ax[1].grid(alpha=0.3)

# panel 3: physics wall vs N (the rate for frontier projection)
for D, rs in sorted(byD.items()):
    rs = sorted(rs, key=lambda r: r["N"])
    if len(rs) >= 2:
        ax[2].plot([r["N"] for r in rs], [r["wall_physics_s"] for r in rs],
                   "^-", label=f"D={D}")
ax[2].set_xscale("log"); ax[2].set_yscale("log")
ax[2].set_xlabel("system size N (spins)"); ax[2].set_ylabel("DMRG wall (s)")
ax[2].set_title("cost vs size (fixed D)"); ax[2].legend(); ax[2].grid(alpha=0.3)

fig.suptitle("LMG x MPS — finite DMRG on the physical N-spin chain (bond-3 long-range MPO), h=0.5 J=1")
fig.tight_layout()
out = os.path.join(here, "ladder.png")
fig.savefig(out, dpi=130)
print("wrote", out)
