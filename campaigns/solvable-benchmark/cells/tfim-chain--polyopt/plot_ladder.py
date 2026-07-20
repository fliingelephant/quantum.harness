#!/usr/bin/env python3
"""Ladder plot for tfim-chain--polyopt: bound + looseness per route."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


cell_dir = pathlib.Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
runs = [run for run in result["runs"] if run.get("obs")]

series = {
    ("sparse", 2): dict(color="#56B4E9", marker="s", label="CS/TS sparse d=2"),
    ("sparse", 3): dict(color="#D55E00", marker="o", label="CS/TS sparse d=3"),
    ("translation", 2): dict(color="#009E73", marker="D",
                             label="translation-invariant d=2"),
}

fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.2))
oracle_drawn = False
for key, style in series.items():
    route, order = key
    selected = sorted(
        (r for r in runs if r.get("route", "sparse") == route and r["order"] == order),
        key=lambda r: r["size"],
    )
    if not selected:
        continue
    sizes = [r["size"] for r in selected]
    values = [r["obs"][0]["value"] for r in selected]
    oracles = [r["obs"][0]["oracle"] for r in selected]
    errors = [r["obs"][0]["rel_err"] for r in selected]
    axes[0].plot(sizes, values, linestyle="-" if len(sizes) > 1 else "none",
                 marker=style["marker"], color=style["color"], label=style["label"])
    axes[0].plot(sizes, oracles, "k--", alpha=0.55,
                 label=None if oracle_drawn else "Exact finite-L")
    oracle_drawn = True
    axes[1].semilogy(sizes, errors, linestyle="-" if len(sizes) > 1 else "none",
                     marker=style["marker"], color=style["color"], label=style["label"])

axes[0].set_xlabel("chain size L")
axes[0].set_ylabel("energy lower bound per site")
axes[0].set_title("TFIM PolyOpt ladder (certified lower bounds)")
axes[0].set_xscale("log", base=2)
axes[0].grid(alpha=0.25)
axes[0].legend(fontsize=8)
axes[1].set_xlabel("chain size L")
axes[1].set_ylabel("relative gap to exact finite-L energy")
axes[1].set_title("Certificate looseness by route")
axes[1].set_xscale("log", base=2)
axes[1].grid(alpha=0.25)
axes[1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=180)
fig.savefig(cell_dir / "ladder.pdf")
print("wrote ladder.png / ladder.pdf")
