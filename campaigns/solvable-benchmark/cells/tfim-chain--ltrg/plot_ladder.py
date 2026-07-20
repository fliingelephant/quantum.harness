#!/usr/bin/env python3
"""Plot LTRG energy and exact-oracle relative error across production rungs."""

import json
import pathlib

import matplotlib.pyplot as plt


cell_dir = pathlib.Path(__file__).resolve().parent
result = json.loads((cell_dir / "result.json").read_text())
runs = [run for run in result["runs"] if "-L" in run["run_id"] and run["obs"]]
sizes = [run["size"] for run in runs]
values = [run["obs"][0]["value"] for run in runs]
oracles = [run["obs"][0]["oracle"] for run in runs]
errors = [run["obs"][0]["rel_err"] for run in runs]

figure, (energy_axis, error_axis) = plt.subplots(2, 1, figsize=(7.2, 6.8), sharex=True)
energy_axis.plot(sizes, values, "o-", label="LTRG: tau squared extrapolation at Dc=150")
energy_axis.plot(sizes, oracles, "s--", label="exact finite-L ground energy")
energy_axis.set_xscale("log", base=2)
energy_axis.set_ylabel("energy per site")
energy_axis.grid(True, which="both", alpha=0.25)
energy_axis.legend(frameon=False)

error_axis.plot(sizes, errors, "o-", color="#b33b2e")
error_axis.set_xscale("log", base=2)
error_axis.set_yscale("log")
error_axis.set_xlabel("PBC chain length L")
error_axis.set_ylabel("relative error")
error_axis.grid(True, which="both", alpha=0.25)
figure.suptitle("tfim-chain × baseline LTRG ladder (J = h = 1, beta = 2L)")
figure.tight_layout()
figure.savefig(cell_dir / "ladder.png", dpi=180)
