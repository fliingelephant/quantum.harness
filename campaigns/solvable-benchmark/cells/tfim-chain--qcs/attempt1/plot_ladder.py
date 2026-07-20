#!/usr/bin/env python3
"""Plot the best QCS energy and measured Slurm cost at each size rung."""

import json
import pathlib

import matplotlib.pyplot as plt


cell = pathlib.Path(__file__).resolve().parent
result = json.loads((cell / "result.json").read_text())

by_size = {}
cost_by_size = {}
for run in result["runs"]:
    size = run["size"]
    cost_by_size[size] = cost_by_size.get(size, 0.0) + run["core_h_sacct"]
    if not run["obs"]:
        continue
    obs = run["obs"][0]
    if size not in by_size or obs["value"] < by_size[size]["value"]:
        by_size[size] = obs

sizes = sorted(by_size)
values = [by_size[size]["value"] for size in sizes]
oracles = [by_size[size]["oracle"] for size in sizes]
errors = [by_size[size]["rel_err"] for size in sizes]
costs = [cost_by_size[size] for size in sizes]

plt.style.use("seaborn-v0_8-whitegrid")
fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.2))

axes[0].plot(sizes, oracles, "o-", color="#30343b", label="exact oracle")
axes[0].plot(sizes, values, "s--", color="#0072b2", label="QCS VQE")
axes[0].set(xlabel="chain length L", ylabel="ground energy per site", title="TFIM energy ladder")
axes[0].legend(frameon=False)

axes[1].semilogy(sizes, errors, "o-", color="#d55e00")
axes[1].set(xlabel="chain length L", ylabel="relative error", title="Oracle-relative error")

axes[2].bar([str(size) for size in sizes], costs, color="#009e73")
axes[2].set(xlabel="chain length L", ylabel="cumulative actual core·h", title="Measured cell cost by rung")

fig.suptitle("tfim-chain × qcs — full-statevector VQE", fontsize=13)
fig.tight_layout()
fig.savefig(cell / "ladder.png", dpi=180, bbox_inches="tight")
print(cell / "ladder.png")
