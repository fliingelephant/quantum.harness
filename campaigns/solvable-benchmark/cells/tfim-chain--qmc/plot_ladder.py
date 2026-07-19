#!/usr/bin/env python3
import json
from pathlib import Path

import matplotlib.pyplot as plt

cell_dir = Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
runs = [run for run in result["runs"] if run["role"].startswith("accepted")]

sizes = [run["size"] for run in runs]
values = [run["obs"][0]["value"] for run in runs]
oracles = [run["obs"][0]["oracle"] for run in runs]
sigmas = [run["obs"][0]["sigma"] or 0.0 for run in runs]

fig, (ax_energy, ax_error) = plt.subplots(2, 1, figsize=(7.0, 7.5), sharex=True)
ax_energy.errorbar(sizes, values, yerr=sigmas, marker="o", capsize=3, label="SSE QMC, beta=4L")
ax_energy.plot(sizes, oracles, marker="x", linestyle="--", label="exact finite-L oracle")
ax_energy.set_xscale("log", base=2)
ax_energy.set_ylabel("energy per site")
ax_energy.legend()
ax_energy.grid(alpha=0.25)

errors = [run["obs"][0]["rel_err"] for run in runs]
ax_error.plot(sizes, errors, marker="o")
ax_error.set_xscale("log", base=2)
ax_error.set_yscale("log")
ax_error.set_xlabel("chain length L")
ax_error.set_ylabel("relative error")
ax_error.grid(alpha=0.25, which="both")

fig.suptitle("Critical periodic TFIM: SSE size ladder")
fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=180)
