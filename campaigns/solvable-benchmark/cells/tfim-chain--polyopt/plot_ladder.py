#!/usr/bin/env python3
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


cell_dir = pathlib.Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
runs = [run for run in result["runs"] if run.get("obs")]

fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.2))
orders = sorted({run["order"] for run in runs})
colors = {2: "#0072B2", 3: "#D55E00"}
markers = {2: "s", 3: "o"}
for index, order in enumerate(orders):
    selected = sorted((run for run in runs if run["order"] == order), key=lambda run: run["size"])
    sizes = [run["size"] for run in selected]
    values = [run["obs"][0]["value"] for run in selected]
    oracles = [run["obs"][0]["oracle"] for run in selected]
    errors = [run["obs"][0]["rel_err"] for run in selected]
    axes[0].plot(
        sizes,
        values,
        marker=markers[order],
        color=colors[order],
        label=f"SDP d={order}",
    )
    axes[0].plot(
        sizes,
        oracles,
        "k--",
        alpha=0.55,
        label="Exact finite-L" if index == 0 else None,
    )
    axes[1].semilogy(
        sizes,
        errors,
        marker=markers[order],
        color=colors[order],
        label=f"d={order}",
    )

axes[0].set_xlabel("chain size L")
axes[0].set_ylabel("energy lower bound per site")
axes[0].set_title("TFIM PolyOpt ladder")
axes[0].set_xscale("log", base=2)
axes[0].grid(alpha=0.25)
axes[0].legend()
axes[1].set_xlabel("chain size L")
axes[1].set_ylabel("relative gap to exact finite-L energy")
axes[1].set_title("Certificate looseness")
axes[1].set_xscale("log", base=2)
axes[1].grid(alpha=0.25)
axes[1].legend()
fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=180)
fig.savefig(cell_dir / "ladder.pdf")
