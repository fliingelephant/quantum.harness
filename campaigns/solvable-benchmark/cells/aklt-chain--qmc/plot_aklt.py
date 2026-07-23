"""Plot AKLT-chain SSE-QMC benchmark: energy convergence + the sign wall.

Reads one or more *.summary.json files (produced by extract_results.jl), each a
list of {L, beta, energy, energy_err, sign, sign_err}. Produces a two-panel
figure: (left) e0/site vs beta per L against the exact -2/3; (right) <sign> vs
beta*L on a log axis showing the exponential sign problem.
"""
import json, sys, glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

files = sys.argv[1:] or sorted(glob.glob("results/*/aklt_sse.summary.json"))
rows = []
for f in files:
    with open(f) as fh:
        for r in json.load(fh):
            rows.append(r)
# dedup/merge by (L,beta) keeping the smallest energy_err (best stats)
best = {}
for r in rows:
    k = (int(r["L"]), float(r["beta"]))
    if k not in best or r["energy_err"] < best[k]["energy_err"]:
        best[k] = r
rows = sorted(best.values(), key=lambda x: (x["L"], x["beta"]))

Ls = sorted({int(r["L"]) for r in rows})
E0 = -2.0 / 3.0
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
cmap = plt.get_cmap("viridis")

for i, L in enumerate(Ls):
    sub = [r for r in rows if int(r["L"]) == L]
    b = np.array([r["beta"] for r in sub])
    e = np.array([r["energy"] for r in sub])
    ee = np.array([r["energy_err"] for r in sub])
    s = np.array([r["sign"] for r in sub])
    c = cmap(i / max(1, len(Ls) - 1))
    ax1.errorbar(b, e, yerr=ee, marker="o", ms=4, capsize=2, color=c, label=f"L={L}")
    ax2.semilogy(b * L, s, marker="s", ms=4, color=c, label=f"L={L}")

ax1.axhline(E0, ls="--", color="k", lw=1, label="exact −2/3")
ax1.set_xlabel(r"$\beta$ (inverse temperature)")
ax1.set_ylabel(r"$e_0/\mathrm{site}$")
ax1.set_title("Energy → −2/3 (thermal projection)")
ax1.legend(fontsize=8, ncol=2)

# reference exponential guide
bl = np.linspace(min(r["beta"] * r["L"] for r in rows), max(r["beta"] * r["L"] for r in rows), 50)
ax2.semilogy(bl, 2.2 * np.exp(-0.074 * bl), ls=":", color="grey", lw=1, label=r"$\propto e^{-0.074\,\beta L}$")
ax2.set_xlabel(r"$\beta L$")
ax2.set_ylabel(r"$\langle \mathrm{sign}\rangle$")
ax2.set_title("Exponential sign problem (biquadratic)")
ax2.legend(fontsize=8, ncol=2)

fig.suptitle("AKLT spin-1 chain — SSE-QMC (StochasticSeriesExpansion.jl): correct but sign-limited",
             fontsize=11)
fig.tight_layout()
out = "aklt_qmc_benchmark.png"
fig.savefig(out, dpi=130, bbox_inches="tight")
print("wrote", out)
