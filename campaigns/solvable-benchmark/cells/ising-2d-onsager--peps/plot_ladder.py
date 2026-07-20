#!/usr/bin/env python3
import json
import pathlib

import matplotlib.pyplot as plt


CELL_DIR = pathlib.Path(__file__).resolve().parent
manifests = []
for path in sorted(CELL_DIR.glob("manifest-redo-chi*.json"), key=lambda p: int(p.stem.split("chi")[-1])):
    manifests.append(json.loads(path.read_text()))
if not manifests:
    raise SystemExit("no rung manifests found")

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 8,
        "axes.labelsize": 9,
        "axes.titlesize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
    }
)
colors = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00"]
fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.0))

exact = sorted(
    max(manifests, key=lambda manifest: len(manifest["observations"]))["observations"],
    key=lambda point: point["T"],
)
temperatures = [obs["T"] for obs in exact]
axes[0].plot(
    temperatures,
    [obs["oracle_internal_energy"] for obs in exact],
    color="#222222",
    linestyle="--",
    linewidth=1.2,
    label="Onsager exact",
)
for color, manifest in zip(colors, manifests):
    obs = sorted(manifest["observations"], key=lambda point: point["T"])
    chi = obs[0]["chi_env"]
    axes[0].plot(
        [point["T"] for point in obs],
        [point["internal_energy_per_site"] for point in obs],
        color=color,
        marker="o",
        linewidth=1.1,
        markersize=3,
        label=f"CTMRG χ={chi}",
    )
axes[0].set_xlabel("Temperature T/J")
axes[0].set_ylabel("Internal energy per site")
axes[0].set_title("Validated energy insertion")
axes[0].legend(frameon=False)

for color, manifest in zip(colors, manifests):
    obs = sorted(manifest["observations"], key=lambda point: point["T"])
    chi = obs[0]["chi_env"]
    converged = [point for point in obs if point["converged"]]
    unconverged = [point for point in obs if not point["converged"]]
    axes[1].plot(
        [point["T"] for point in converged],
        [max(point["ctmrg_residual"], 1.0e-16) for point in converged],
        color=color,
        marker="o",
        linestyle="none",
        markersize=4,
        label=f"χ={chi}",
    )
    axes[1].plot(
        [point["T"] for point in unconverged],
        [point["ctmrg_residual"] for point in unconverged],
        color=color,
        marker="x",
        linestyle="none",
        markersize=5,
    )
axes[1].axhline(1.0e-8, color="#222222", linestyle="--", linewidth=1.0, label="tolerance")
axes[1].set_yscale("log")
axes[1].set_xlabel("Temperature T/J")
axes[1].set_ylabel("CTMRG residual")
axes[1].set_title("Critical convergence (× = capped)")
axes[1].legend(frameon=False, ncol=2)

chis = []
energy_errors_t2 = []
free_errors_t2 = []
magnetization_errors_t2 = []
for manifest in manifests:
    obs = manifest["observations"]
    chis.append(obs[0]["chi_env"])
    t2 = min(obs, key=lambda point: abs(point["T"] - 2.0))
    energy_errors_t2.append(max(t2["internal_energy_rel_err"], 1.0e-18))
    free_errors_t2.append(max(t2["free_energy_rel_err"], 1.0e-18))
    magnetization_errors_t2.append(max(t2["magnetization_rel_err"], 1.0e-18))
axes[2].plot(chis, energy_errors_t2, color="#D55E00", marker="o", linewidth=1.2, label="u error")
axes[2].plot(chis, free_errors_t2, color="#0072B2", marker="s", linewidth=1.2, label="f error")
axes[2].plot(chis, magnetization_errors_t2, color="#009E73", marker="^", linewidth=1.2, label="|m| error")
axes[2].set_xscale("log", base=2)
axes[2].set_yscale("log")
axes[2].set_xlabel("Environment dimension χ_env")
axes[2].set_ylabel("Relative error")
axes[2].set_title("Environment ladder at T=2")
axes[2].set_xticks(chis, labels=[str(chi) for chi in chis])
axes[2].legend(frameon=False)

for label, axis in zip(("A", "B", "C"), axes):
    axis.text(-0.16, 1.06, label, transform=axis.transAxes, fontweight="bold", fontsize=10, va="top")
    axis.spines["top"].set_visible(False)
    axis.spines["right"].set_visible(False)
    axis.grid(True, which="major", color="#D9D9D9", linewidth=0.5)

fig.tight_layout(w_pad=1.8)
fig.savefig(CELL_DIR / "ladder.png", dpi=300, bbox_inches="tight")
fig.savefig(CELL_DIR / "ladder.pdf", bbox_inches="tight")
