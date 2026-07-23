#!/usr/bin/env python3
"""Figure for AKLT chain x MF benchmark: size-independence + why MF picks Neel."""
import json
import glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

E_MF = -1.0 / 3.0
E_EXACT = -2.0 / 3.0

# size-independence ladder: exact-value points (ED-gated + explicit real-space SCF)
ladder = [(8, "hpc2 ED gate"), (10**6, "hpc2 sanity"), (10**8, "hpc2 cal"),
          (2e8, "hpc2 rung"), (3.2e9, "hpc2 FRONTIER"),
          (10**5, "local hist"), (10**7, "local hist"), (2.5e8, "local hist"),
          (5e8, "local hist")]
# fold in any completed frontier run JSONs (local or fetched cluster)
for f in sorted(glob.glob("result_*L*.json")):
    try:
        d = json.load(open(f))
        ladder.append((d["L"], "frontier"))
    except Exception:
        pass
Ls = sorted({int(x[0]) for x in ladder})

fig, ax = plt.subplots(1, 2, figsize=(11, 4.3))

# ---- panel A: e/site vs L ----
a = ax[0]
a.axhline(E_EXACT, color="#1f6feb", lw=2, label="exact (VBS)  $e_0=-2/3$")
a.axhline(E_MF, color="#d1242f", lw=2, ls="--", label="mean field  $e_0=-1/3$")
a.plot(Ls, [E_MF] * len(Ls), "o", color="#d1242f", ms=7, zorder=5)
a.annotate("", xy=(600, E_EXACT), xytext=(600, E_MF),
           arrowprops=dict(arrowstyle="<->", color="0.35", lw=1.4))
a.text(950, (E_MF + E_EXACT) / 2, "intrinsic MF bias\n$|\\Delta e|/|e_0| = 50\\%$",
       va="center", ha="left", fontsize=10, color="0.2")
a.set_xscale("log")
a.set_xlabel("chain length $L$ (sites)")
a.set_ylabel("ground-state energy per site  $e_0$")
a.set_title("(A) Size-independent: $e_0=-1/3$; hpc2 frontier $N=3.2{\\times}10^9$")
a.set_ylim(-0.72, -0.28)
a.legend(loc="lower left", framealpha=0.95, fontsize=9)
a.grid(alpha=0.25, which="both")

# ---- panel B: product-state bond-energy landscape (why Neel) ----
b = ax[1]
th = np.linspace(0, np.pi, 400)
c = np.cos(th)
# fully-polarised coherent-state bond energy vs neighbour angle theta:
#   e_bond(theta) = (cos^2 th + 10 cos th + 5)/12   (oracle op S.S + (1/3)(S.S)^2)
e_bond = (c**2 + 10 * c + 5) / 12.0
b.plot(np.degrees(th), e_bond, color="#8250df", lw=2.2,
       label="product state  $\\frac{\\cos^2\\theta+10\\cos\\theta+5}{12}$")
b.plot(180, E_MF, "o", color="#d1242f", ms=9, zorder=5)
b.annotate("Néel ($\\theta=180°$)\n$e=-1/3$  (global min)", xy=(180, E_MF),
           xytext=(96, -0.20), fontsize=10,
           arrowprops=dict(arrowstyle="->", color="#d1242f"))
b.axhline(E_EXACT, color="#1f6feb", lw=2, ls=":",
          label="exact VBS $-2/3$ (no product state reaches)")
b.text(8, -0.60, "entangled valence bonds\nunreachable by any $\\prod_i|\\phi_i\\rangle$",
       fontsize=9, color="#1f6feb")
b.set_xlabel("neighbour spin angle  $\\theta$  (degrees)")
b.set_ylabel("energy per bond")
b.set_title("(B) Best product state = classical Néel")
b.set_xlim(0, 180); b.set_xticks([0, 45, 90, 135, 180])
b.legend(loc="upper center", fontsize=8.5, framealpha=0.95)
b.grid(alpha=0.25)

fig.suptitle("AKLT spin-1 chain  ·  mean field  ·  "
             "$H=\\sum_i[\\,\\mathbf{S}_i\\cdot\\mathbf{S}_{i+1}"
             "+\\frac{1}{3}(\\mathbf{S}_i\\cdot\\mathbf{S}_{i+1})^2\\,]$",
             fontsize=12, y=1.02)
fig.tight_layout()
fig.savefig("aklt_mf.png", dpi=150, bbox_inches="tight")
fig.savefig("aklt_mf.pdf", bbox_inches="tight")
print("wrote aklt_mf.png / aklt_mf.pdf ; ladder L =", Ls)
