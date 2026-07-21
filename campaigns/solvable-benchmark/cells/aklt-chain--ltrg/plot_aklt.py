#!/usr/bin/env python3
"""Plot AKLT LTRG results from a fetched grid.csv.

Four panels:
  (a) u(beta) -> e0 = -2/3 (thermodynamic L), with the oracle line;
  (b) |u(beta) - e0| on a log axis -> exponential (gapped) approach ~ e^{-beta*Delta};
  (c) kept bond chi(beta) collapsing toward ~4 (the thermal MPO -> |VBS><VBS|);
  (d) tau->0 and Dc convergence of e0 at the deepest beta.
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

E0 = -2.0 / 3.0
SZSZ = -4.0 / 9.0
CELL = Path(__file__).parent
grid_path = Path(sys.argv[1]) if len(sys.argv) > 1 else CELL / "grid.csv"
out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else CELL / "aklt_ltrg.png"

rows = []
with open(grid_path) as f:
    for r in csv.DictReader(f):
        rows.append({k: (float(v) if k not in ("L", "Dc") else int(float(v))) for k, v in r.items()})

Ls = sorted({r["L"] for r in rows})
Dcs = sorted({r["Dc"] for r in rows})
taus = sorted({r["tau"] for r in rows})
betas = sorted({r["beta"] for r in rows})
Lthermo = max(Ls)
Dcmax = max(Dcs)
taumin = min(taus)

fig, axes = plt.subplots(2, 2, figsize=(11, 8))
ax = axes.ravel()

# (a) u(beta) at thermodynamic L, smallest tau, each Dc
for dc in Dcs:
    xs = sorted([r for r in rows if r["L"] == Lthermo and r["Dc"] == dc and r["tau"] == taumin],
                key=lambda r: r["beta"])
    ax[0].plot([r["beta"] for r in xs], [r["energy_per_site"] for r in xs],
               "o-", ms=4, label=f"Dc={dc}")
ax[0].axhline(E0, color="k", ls="--", lw=1, label="oracle $-2/3$")
ax[0].set_xlabel(r"$\beta$"); ax[0].set_ylabel(r"$u(\beta)=\langle H\rangle/N$")
ax[0].set_title(rf"(a) energy per site $\to -2/3$  (L={Lthermo}, $\tau$={taumin})")
ax[0].legend(fontsize=8)

# (b) |u - e0| log axis: thermal decay until each L hits its precision floor
for L, lab in ((1048576, "L=$2^{20}$ (floor ~1e-11)"), (Lthermo, "L=$2^{30}$ (doubling floor ~1e-8)")):
    xs = sorted([r for r in rows if r["L"] == L and r["Dc"] == 120 and r["tau"] == taumin],
                key=lambda r: r["beta"])
    res = [max(abs(r["energy_per_site"] - E0), 1e-13) for r in xs]
    ax[1].semilogy([r["beta"] for r in xs], res, "o-", ms=4, label=lab)
bb = np.linspace(8, 40, 50)
ax[1].semilogy(bb, 0.5 * np.exp(-0.70 * bb), "k:", lw=1, label=r"$\propto e^{-0.70\beta}$ (gap)")
ax[1].set_ylim(1e-13, 1e-2)
ax[1].set_xlabel(r"$\beta$"); ax[1].set_ylabel(r"$|u(\beta)-e_0|$")
ax[1].set_title("(b) gap-driven decay onto each size's precision floor (Dc=120)")
ax[1].legend(fontsize=8)

# (c) chi(beta) collapse toward the VBS projector rank (~4)
for dc in Dcs:
    xs = sorted([r for r in rows if r["L"] == Lthermo and r["Dc"] == dc and r["tau"] == taumin],
                key=lambda r: r["beta"])
    ax[2].plot([r["beta"] for r in xs], [max(r["chi_a"], r["chi_b"]) for r in xs],
               "o-", ms=4, label=f"Dc={dc}")
ax[2].axhline(4, color="r", ls=":", lw=1, label=r"$\chi^2=4$ (VBS)")
ax[2].set_xlabel(r"$\beta$"); ax[2].set_ylabel(r"kept bond $\chi$")
ax[2].set_title("(c) thermal MPO collapses onto the $\\chi=2$ VBS")
ax[2].legend(fontsize=8)

# (d) tau->0 at the deepest beta, each Dc  (and szsz inset text)
bmax = 48.0 if any(abs(r["beta"] - 48) < 1e-9 for r in rows) else max(betas)
for dc in Dcs:
    xs = sorted([r for r in rows if r["L"] == Lthermo and r["Dc"] == dc and r["beta"] == bmax],
                key=lambda r: r["tau"])
    if len(xs) >= 1:
        ax[3].plot([r["tau"]**2 for r in xs], [r["energy_per_site"] for r in xs],
                   "o-", ms=5, label=f"Dc={dc}")
ax[3].axhline(E0, color="k", ls="--", lw=1, label="oracle $-2/3$")
ax[3].set_xlabel(r"$\tau^2$"); ax[3].set_ylabel(r"$u(\beta_{\max})$")
ax[3].set_title(rf"(d) $\tau\to0$ & $D_c$ convergence at $\beta$={bmax:g}")
ax[3].legend(fontsize=8)

fig.suptitle(r"AKLT spin-1 chain by LTRG  —  $H=\sum_i[\,S_i\cdot S_{i+1}+\frac{1}{3}(S_i\cdot S_{i+1})^2\,]$",
             fontsize=12)
fig.tight_layout(rect=[0, 0, 1, 0.97])
fig.savefig(out_path, dpi=130)
print(f"wrote {out_path}")

# also print a compact summary table
print("\nThermodynamic (L=%d), tau=%g:" % (Lthermo, taumin))
print(" beta   Dc     u            u-e0        szsz         chi")
for dc in Dcs:
    for r in sorted([r for r in rows if r["L"] == Lthermo and r["Dc"] == dc and r["tau"] == taumin],
                    key=lambda r: r["beta"]):
        print(f" {r['beta']:5g} {r['Dc']:4d}  {r['energy_per_site']:.9f}  {r['energy_per_site']-E0:+.2e}  "
              f"{r['szsz_r1']:.7f}  {max(r['chi_a'],r['chi_b'])}")
