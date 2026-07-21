#!/usr/bin/env python3
"""Plot the lmg--ed collective-block ED scaling: exactness, O(N) cost, thermo limit.

Reads scaling_manifest.jsonl (+ optional frontier_manifest.jsonl) and renders one
figure with three panels:
  (1) wall time vs N (log-log)   -> O(N), and wide cores don't help (serial)
  (2) peak RSS vs N (log-log)    -> O(N) memory; the binding frontier lever
  (3) |e0(N) - e0_thermo| vs N   -> ~1/N approach to the exact -0.3125,
                                    with the (machine-precision) rel_err vs oracle
"""
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CELL = Path(__file__).resolve().parent


def load(name):
    p = CELL / name
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


rows = sorted(load("scaling_manifest.jsonl") + load("anchor_manifest.jsonl")
              + load("frontier_manifest.jsonl"), key=lambda r: r["N"])
N = np.array([r["N"] for r in rows], float)
wm = np.array([r["wall_mine_s"] for r in rows], float)
wo = np.array([r.get("wall_oracle_s") or np.nan for r in rows], float)
pk = np.array([r["peak_rss_bytes"] for r in rows], float) / 2**30
dev = np.array([abs(r["value"] - r["e0_thermodynamic"]) for r in rows], float)
rel = np.array([r.get("rel_err") if r.get("rel_err") is not None else np.nan
                for r in rows], float)
e0t = rows[0]["e0_thermodynamic"]
Nmax = int(N.max())

fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
fig.suptitle(r"LMG $\times$ ED (collective-block, custom NumPy/SciPy):  "
             r"$H=-\frac{J}{N}S_x^2-h\,S_z$,  $h/J=0.5$ (broken),  "
             r"GS sector $j=N/2$ (dim $N{+}1$)", fontsize=12)

ax[0].loglog(N, wm, "o-", label="z-basis solver (eigvals only)", color="#1f77b4")
ax[0].loglog(N, wo, "s--", label="x-basis oracle (w/ eigvec)", color="#d62728")
ax[0].loglog(N, 0.46e-6 * N, ":", color="gray", label=r"$\propto N$")
ax[0].set_xlabel("N (spins)"); ax[0].set_ylabel("wall time (s)")
ax[0].set_title("O(N) wall — serial (wide cores don't help)")
ax[0].legend(fontsize=8); ax[0].grid(True, which="both", alpha=0.3)

ax[1].loglog(N, pk, "o-", color="#2ca02c", label="peak RSS")
ax[1].loglog(N, 80.0 * N / 2**30, ":", color="gray", label=r"$\approx 80$ B/spin")
ax[1].axhline(3000, color="#9467bd", ls="-.", lw=1, label="i96m3tu 3 TB node")
ax[1].axhline(500, color="#8c564b", ls="-.", lw=1, label="i64m512u 500 GB")
ax[1].set_xlabel("N (spins)"); ax[1].set_ylabel("peak RSS (GB)")
ax[1].set_title("O(N) memory — the binding frontier lever")
ax[1].legend(fontsize=8); ax[1].grid(True, which="both", alpha=0.3)

ax[2].loglog(N, dev, "o-", color="#ff7f0e",
             label=r"$|e_0(N)-e_0^{\infty}|$")
ax[2].loglog(N, 0.0679 / N, ":", color="gray", label=r"$\propto 1/N$")
ax[2].set_xlabel("N (spins)")
ax[2].set_ylabel(r"$|e_0(N) - (-0.3125)|$")
ax[2].set_title(r"$1/N$ approach to exact $e_0^{\infty}=-5/16$")
ax[2].legend(fontsize=8); ax[2].grid(True, which="both", alpha=0.3)

# annotate the frontier point + its machine-precision rel_err
relmax = rel[np.isfinite(rel)]
relnote = np.nanmax(relmax) if relmax.size else float("nan")
ax[2].annotate(f"largest N={Nmax:,}\nrel_err vs oracle $\\leq$ {relnote:.1e}",
               xy=(N[-1], dev[-1]), xytext=(0.05, 0.08),
               textcoords="axes fraction", fontsize=8,
               arrowprops=dict(arrowstyle="->", color="black", lw=0.8))

fig.tight_layout(rect=[0, 0, 1, 0.94])
out = CELL / "lmg_ed_scaling.png"
fig.savefig(out, dpi=130)
print("wrote", out)
print(f"largest N = {Nmax:,}   rel_err(max over runs) = {relnote:.3e}")
