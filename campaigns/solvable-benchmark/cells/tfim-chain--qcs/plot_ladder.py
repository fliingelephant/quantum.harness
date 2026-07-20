#!/usr/bin/env python3
"""Plot the best QCS (MPS-circuit VQE) energy, oracle-relative error, and
measured Slurm cost at each size rung. Reads result.json from this directory."""

import json
import pathlib

import matplotlib.pyplot as plt


cell = pathlib.Path(__file__).resolve().parent
result = json.loads((cell / "result.json").read_text())

by_size = {}
cost_by_size = {}
for run in result["runs"]:
    size = run["size"]
    cost_by_size[size] = cost_by_size.get(size, 0.0) + (run.get("core_h") or 0.0)
    val, orac, rel = run.get("value"), run.get("oracle"), run.get("rel_err")
    if val is None:
        continue
    if size not in by_size or val < by_size[size]["value"]:
        by_size[size] = {"value": val, "oracle": orac, "rel_err": rel}

sizes = sorted(by_size)
values = [by_size[s]["value"] for s in sizes]
oracles = [by_size[s]["oracle"] for s in sizes]
errors = [by_size[s]["rel_err"] for s in sizes]
costs = [cost_by_size[s] for s in sizes]

plt.style.use("seaborn-v0_8-whitegrid")
fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.2))

axes[0].plot(sizes, oracles, "o-", color="#30343b", label="exact oracle (Jordan–Wigner)")
axes[0].plot(sizes, values, "s--", color="#0072b2", label="QCS MPS-circuit VQE")
axes[0].set_xscale("log", base=2)
axes[0].set(xlabel="chain length L", ylabel="ground energy per site $e_0$", title="TFIM energy ladder (critical, h=J=1)")
axes[0].legend(frameon=False)

axes[1].loglog(sizes, errors, "o-", color="#d55e00", base=2)
axes[1].set(xlabel="chain length L", ylabel="relative error |ΔE|/|E|", title="Oracle-relative error")

axes[2].bar([str(s) for s in sizes], costs, color="#009e73")
axes[2].set(xlabel="chain length L", ylabel="actual core·h (sacct)", title="Measured cell cost by rung")

fig.suptitle("tfim-chain × qcs — MPS-circuit VQE (TensorCircuit-NG / JAX-CPU)", fontsize=13)
fig.tight_layout()
fig.savefig(cell / "ladder.png", dpi=180, bbox_inches="tight")
print(cell / "ladder.png")
