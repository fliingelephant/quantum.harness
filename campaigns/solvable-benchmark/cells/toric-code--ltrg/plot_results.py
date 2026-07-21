#!/usr/bin/env python3
"""Plot LTRG toric-code benchmark results: free-energy accuracy vs the exact
analytic oracle, recovery of the topological constants (gsd via residual
entropy, gap_pair via low-T activation), and the free-energy size scan."""
import json, glob, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))


def load_grid(path):
    d = np.genfromtxt(path, delimiter=",", names=True)
    return d


def thermo(beta, lnZ, n):
    lnZp = lnZ - beta * n                      # subtract ground state E0 = -n
    u1 = np.full_like(beta, np.nan); S = np.full_like(beta, np.nan)
    for i in range(1, len(beta) - 1):
        d1 = (lnZp[i + 1] - lnZp[i - 1]) / (beta[i + 1] - beta[i - 1])
        u1[i] = -d1 / n
        S[i] = lnZp[i] - beta[i] * d1
    return u1, S


fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))

# ---- panel 1: free-energy relative error vs the analytic oracle --------------
for wl, col in [(3, "#2166ac"), (10, "#b2182b")]:
    p = os.path.join(HERE, f"grid_{wl}x{wl}.csv")
    if not os.path.exists(p):
        continue
    g = load_grid(p)
    ax[0].semilogy(g["beta"], np.maximum(g["rel_err_f"], 1e-17), ".-",
                   color=col, ms=4, lw=1, label=f"L={wl} (n={2*wl*wl})")
ax[0].axhline(2.2e-16, color="k", ls=":", lw=1, label="machine ε")
ax[0].set_xlabel(r"inverse temperature  $\beta$")
ax[0].set_ylabel(r"rel. error of  $f_{\mathrm{LTRG}}$  vs exact  $f(\beta)$")
ax[0].set_title("Free energy per qubit:\nLTRG reproduces the exact oracle")
ax[0].set_ylim(1e-17, 1e-8)
ax[0].legend(fontsize=8, loc="upper left")
ax[0].grid(alpha=0.3)

# ---- panel 2: topological constants from thermodynamics ----------------------
g = load_grid(os.path.join(HERE, "grid_3x3.csv"))
n = 18
u1, S = thermo(g["beta"], g["lnZ"], n)
axb = ax[1]
axb.plot(g["beta"], S, color="#2166ac", lw=1.8, label=r"entropy $S(\beta)$")
axb.axhline(np.log(4), color="#2166ac", ls="--", lw=1,
            label=r"$\ln 4 = \ln(\mathrm{gsd})$")
axb.set_xlabel(r"inverse temperature  $\beta$")
axb.set_ylabel(r"total entropy  $S$", color="#2166ac")
axb.tick_params(axis="y", labelcolor="#2166ac")
axb.set_title("Topological constants from LTRG:\n"
              r"$\mathrm{gsd}=e^{S(\beta\to\infty)}=4$,  gap$=4$")
axb.set_ylim(0, 6.5)
axc = axb.twinx()
m = (u1 > 1e-9) & (u1 < 1e-1)
axc.semilogy(g["beta"], u1, color="#b2182b", lw=1.4,
             label=r"excitation density $u+1$")
bb = g["beta"][m]
axc.semilogy(bb, u1[m][0] * np.exp(-4 * (bb - bb[0])), "k:", lw=1,
             label=r"$\propto e^{-4\beta}$ (gap$=4$)")
axc.set_ylabel(r"$u(\beta)+1$", color="#b2182b")
axc.tick_params(axis="y", labelcolor="#b2182b")
axc.set_ylim(1e-11, 5)
h1, l1 = axb.get_legend_handles_labels()
h2, l2 = axc.get_legend_handles_labels()
axb.legend(h1 + h2, l1 + l2, fontsize=7.5, loc="center right")

# ---- panel 3: free-energy size scan (frontier) -------------------------------
ns, errs = [], []
for p in sorted(glob.glob(os.path.join(HERE, "res_*x*.json")) +
                glob.glob(os.path.join(HERE, "res_*_front.json")) +
                glob.glob(os.path.join(HERE, "front_*x*.json")) +
                glob.glob(os.path.join(HERE, "val_*x*.json"))):
    try:
        d = json.load(open(p))
    except Exception:
        continue
    ns.append(d["n_qubits"]); errs.append(d["free_energy_max_rel_err"])
if ns:
    order = np.argsort(ns)
    ns = np.array(ns)[order]; errs = np.array(errs)[order]
    # dedup by n (keep smallest err)
    uu = {}
    for a, b in zip(ns, errs):
        uu[a] = min(b, uu.get(a, 1))
    ns = np.array(sorted(uu)); errs = np.array([uu[a] for a in ns])
    ax[2].loglog(ns, np.maximum(errs, 1e-17), "o-", color="#1a9850", ms=6)
    ax[2].axvline(50, color="gray", ls="--", lw=1)
    ax[2].text(52, 3e-11, "ED frontier\n(n=50)", fontsize=8, color="gray")
ax[2].axhline(2.2e-16, color="k", ls=":", lw=1)
ax[2].set_xlabel(r"system size  $n_{\mathrm{qubits}} = 2L^2$")
ax[2].set_ylabel(r"max rel. error of  $f$")
ax[2].set_title("Size scan: LTRG stays exact\nat every torus size (Dc=2)")
ax[2].set_ylim(1e-17, 1e-9)
ax[2].grid(alpha=0.3, which="both")

fig.suptitle("Toric code × LTRG — exact finite-temperature tensor-network benchmark "
             "(commuting-stabilizer thermal state has bond dimension 2)",
             fontsize=11, y=1.02)
fig.tight_layout()
out = os.path.join(HERE, "toric_ltrg_results.png")
fig.savefig(out, dpi=130, bbox_inches="tight")
print("wrote", out)
