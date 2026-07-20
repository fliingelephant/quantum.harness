#!/usr/bin/env python3
import json
import pathlib

import matplotlib.pyplot as plt

cell_dir = pathlib.Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
runs = [run for run in result["runs"] if run.get("state") == "COMPLETED" and run.get("obs")]
sizes = [run["size"] for run in runs]
errors = [run["obs"][0]["rel_err"] for run in runs]
costs = [run["core_h_sacct"] for run in runs]

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.2, 7.2), sharex=True)
ax1.semilogy(sizes, errors, "o-", color="#2369bd")
ax1.axhline(1e-8, color="#bd3f23", linestyle="--", label="oracle tolerance")
ax1.set_ylabel("relative error in E₀/L")
ax1.grid(alpha=0.25)
ax1.legend()

ax2.semilogy(sizes, costs, "o-", color="#248f5a")
ax2.axhline(100, color="#bd3f23", linestyle="--", label="single-run cap")
ax2.set_xlabel("chain length L")
ax2.set_ylabel("actual core·h")
ax2.grid(alpha=0.25)
ax2.legend()

fig.suptitle("TFIM chain × symmetry-resolved ED ladder")
fig.tight_layout()
fig.savefig(cell_dir / "ladder.png", dpi=180)
fig.savefig(cell_dir / "ladder.svg")
