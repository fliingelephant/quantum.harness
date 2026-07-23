#!/usr/bin/env python3
"""Plot the kicked-Ising SFF result: K(t) vs Floquet time t (self-dual TM route
vs the BKP thermodynamic-limit ramp) and finite-L convergence. Reads the two
cluster manifests. Usage: python plot_sff.py manifest_validate.json manifest_frontier.json out.png"""
import json, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

manifests = [json.load(open(p)) for p in sys.argv[1:-1]]
out = sys.argv[-1]

# merge runs by t with method precedence: dense-V0 (exact) > block (certified)
# > krylov (superseded negative control). K_at_L (finite-L panel) comes from the
# dense rows; the block K_TL for t=10 is the even-L limit K128 (m + (-1)-pair).
RANK = {"dense-V0": 3, "block": 2}
byt = {}
for mf in manifests:
    for r in mf["runs"]:
        rank = RANK.get(r["method"], 1)
        if rank >= RANK.get(byt.get(r["t"], {}).get("method"), 0):
            byt[r["t"]] = r
ts = sorted(byt)

def bkp(t):
    return (2*t-1) if (t % 2 == 1 and t <= 5) else (2*t if t % 2 == 1 else None)

K_TL = [byt[t]["K128_ritz"] if byt[t]["method"] == "block"
        else byt[t].get("K_TL", byt[t].get("K_TL_nunit")) for t in ts]
bkp_odd_t = [t for t in ts if t % 2 == 1]
bkp_odd_v = [bkp(t) for t in bkp_odd_t]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

# panel 1: the ramp K(t) vs t, TM (L->inf) vs BKP
ax1.plot(ts, K_TL, "o", ms=7, color="#1f77b4", label="PEPS space-time TM (L→∞)", zorder=3)
tt = np.linspace(0.7, max(ts)+0.3, 200)
ax1.plot(tt, 2*tt, "-", color="#888", lw=1.2, label="COE ramp 2t")
ax1.plot(tt, 2*tt-1, "--", color="#bbb", lw=1.0, label="2t−1")
ax1.plot(bkp_odd_t, bkp_odd_v, "x", ms=10, color="#d62728", mew=2,
         label="BKP exact (odd t: 2t−1 t≤5, 2t t≥7)", zorder=4)
ax1.axvline(6, color="#ccc", ls=":", lw=1)
ax1.annotate("2t−1 → 2t\ncrossover (t=7)", (6.05, 3), fontsize=8, color="#555")
ax1.set_xlabel("Floquet time t"); ax1.set_ylabel("K(t)  (disorder-averaged SFF)")
ax1.set_title("Spectral form factor ramp, self-dual point")
ax1.legend(fontsize=8, loc="upper left"); ax1.grid(alpha=0.3)

# panel 2: finite-L convergence for a few odd t (dense-ladder t's only)
Ls_all = manifests[0].get("Ls", [8,10,12,16,24,32,48,64,96,128])
for t in [3, 5, 7]:
    if t in byt and "K_at_L" in byt[t]:
        kal = byt[t]["K_at_L"]
        Ls = sorted(int(L) for L in kal)
        vals = [kal[str(L)] for L in Ls]
        ax2.plot(Ls, vals, "o-", ms=4, label=f"t={t} (→{bkp(t)})")
        ax2.axhline(bkp(t), color="#ccc", ls="--", lw=0.8)
ax2.set_xlabel("system size L"); ax2.set_ylabel("K(t, L)")
ax2.set_xscale("log", base=2)
ax2.set_title("Finite-L → thermodynamic limit (exact TM)")
ax2.legend(fontsize=8); ax2.grid(alpha=0.3)

fig.tight_layout()
fig.savefig(out, dpi=140)
print("wrote", out)
