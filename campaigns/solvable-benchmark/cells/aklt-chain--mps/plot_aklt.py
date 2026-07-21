#!/usr/bin/env python3
"""Plot the aklt-chain--mps benchmark from result.json.

Two panels telling the exact-representation story:
  A) accuracy vs system size — finite-L DMRG and the thermodynamic limit (VUMPS)
     all sit at machine precision => largest honest size = L=infinity.
  B) accuracy vs bond dimension D — flat at machine precision => D is a COST knob,
     not an accuracy knob (the AKLT ground state is an exact chi=2 MPS).
"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

res = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "result.json"))
runs = res["runs"]
EPS = 2.22e-16
FLOOR = 1e-17

dser = sorted((r["D"], max(r["rel_err"], FLOOR)) for r in runs
              if r["regime"] == "infinite" and r["observable"] == "e0_per_site")
lser = sorted((r["L"], max(r["rel_err"], FLOOR)) for r in runs
              if r["regime"] == "finite-OBC" and r["observable"] == "e0_total")
# thermodynamic-limit accuracy = D=2 VUMPS e0/site rel_err
inf_re = max(next(e for d, e in dser if d == 2), FLOOR)

fig, (axA, axB) = plt.subplots(1, 2, figsize=(11, 4.3))

# Panel A — accuracy vs system size
if lser:
    Ls, Lre = zip(*lser)
    axA.loglog(Ls, Lre, "o-", color="#2a6f97", label="finite DMRG, OBC (E vs $-2(L{-}1)/3$)")
axA.axhline(inf_re, ls="--", color="#c1121f", lw=1.6,
            label=f"thermodynamic limit $L=\\infty$ (VUMPS $D{{=}}2$): {inf_re:.0e}")
axA.axhspan(FLOOR, EPS, color="0.85", zorder=0, label="machine precision")
axA.set_xlabel("system size  $L$  (sites)")
axA.set_ylabel(r"relative error of  $e_0/\mathrm{site}$  vs exact $-2/3$")
axA.set_title("Accuracy vs size — largest size is $L=\\infty$, exact")
axA.set_ylim(FLOOR, 1e-10)
axA.legend(fontsize=8, loc="upper right")
axA.grid(True, which="both", ls=":", alpha=0.4)

# Panel B — accuracy vs bond dimension (cost knob)
if dser:
    Ds, Dre = zip(*dser)
    axB.semilogy(Ds, Dre, "s-", color="#588157", label=r"VUMPS $e_0/\mathrm{site}$ rel. err")
axB.axhspan(FLOOR, EPS, color="0.85", zorder=0, label="machine precision")
axB.axvline(2, ls=":", color="#bc6c25", label="exact Schmidt rank $\\chi=2$")
axB.set_xlabel("bond dimension  $D$")
axB.set_ylabel(r"relative error of  $e_0/\mathrm{site}$")
axB.set_title("Accuracy vs $D$ — flat: $D$ is a cost knob, not accuracy")
axB.set_ylim(FLOOR, 1e-10)
axB.legend(fontsize=8, loc="upper right")
axB.grid(True, which="both", ls=":", alpha=0.4)

fig.suptitle("AKLT spin-1 chain (MPS): exact bond-dimension-2 valence-bond solid  "
             r"— $e_0/N=-2/3$, string order $=-4/9$, $\xi=1/\ln 3$", fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig("aklt_mps.png", dpi=140)
fig.savefig("aklt_mps.pdf")
print("wrote aklt_mps.png / aklt_mps.pdf")
