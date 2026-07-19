#!/usr/bin/env python3
"""Render the corrected deterministic Dc ladder, diagnosis, and cost geometry."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt


CELL_DIR = Path(__file__).resolve().parent


def obs(run: dict, name: str) -> dict:
    return next(item for item in run["obs"] if item["name"] == name)


def main() -> None:
    result = json.loads((CELL_DIR / "result.json").read_text())
    by_id = {run["run_id"]: run for run in result["runs"]}
    validated = [by_id[run_id] for run_id in result["validated_ladder_run_ids"]]

    plt.rcParams.update(
        {
            "font.size": 8.5,
            "axes.labelsize": 9,
            "axes.titlesize": 9.5,
            "legend.fontsize": 7.5,
            "figure.dpi": 150,
        }
    )
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.35), constrained_layout=True)
    ax_err, ax_diag, ax_cost = axes

    blue, orange, green, gray = "#0072B2", "#D55E00", "#009E73", "#666666"
    dcs = [run["size"] for run in validated]
    for name, label, color, marker, linestyle in (
        ("internal_energy_per_site", "u(Tc)", blue, "o", "-"),
        ("free_energy_per_site", "f(Tc)", orange, "s", "--"),
        ("logz_per_site", "ln Z/N", green, "^", ":"),
    ):
        ax_err.plot(
            dcs,
            [obs(run, name)["rel_err"] for run in validated],
            color=color,
            marker=marker,
            markersize=4,
            linewidth=1.25,
            linestyle=linestyle,
            label=label,
        )
    ax_err.set(
        xscale="log",
        yscale="log",
        xlabel="retained dimension Dc",
        ylabel="relative error",
        title="Validated accuracy ladder",
    )
    ax_err.legend(frameon=False)

    original = by_id["ising-2d-onsager--ltrg-Dc256"]
    diagnostic_ids = [
        "ising-2d-onsager--ltrg-redo-Dc256-h5e-3",
        "ising-2d-onsager--ltrg-redo-Dc256-h5e-5",
        "ising-2d-onsager--ltrg-redo-Dc256-h5e-4-r2048",
        "ising-2d-onsager--ltrg-redo-Dc256-h5e-4-r8192",
    ]
    diagnostics = [original, *(by_id[run_id] for run_id in diagnostic_ids)]
    labels = ["h=5e-4\nauto", "h=5e-3\nauto", "h=5e-5\nauto", "h=5e-4\nr2048", "h=5e-4\nr8192"]
    diag_err = [obs(run, "internal_energy_per_site")["rel_err"] for run in diagnostics]
    ax_diag.plot(range(len(diagnostics)), diag_err, color=blue, marker="o", linewidth=1.2)
    ax_diag.set_xticks(range(len(diagnostics)), labels, rotation=25, ha="right")
    ax_diag.set(
        yscale="log",
        ylabel="relative error in u(Tc)",
        title="Estimator / row diagnosis (Dc=256)",
    )
    ax_diag.annotate(
        "false row plateau",
        xy=(0, diag_err[0]),
        xytext=(0.42, diag_err[0] * 0.55),
        arrowprops={"arrowstyle": "->", "color": gray, "lw": 0.8},
        color=gray,
    )

    ax_cost.plot(
        dcs,
        [run["core_h_sacct"] for run in validated],
        color=gray,
        marker="o",
        markersize=4,
        linewidth=1.2,
        label="validated actual",
    )
    termination = result["ladder_termination"]
    ax_cost.scatter(
        [termination["next_size"]],
        [termination["projected_next_core_h"]],
        color=orange,
        marker="X",
        s=42,
        label="projected next rung",
        zorder=3,
    )
    ax_cost.axhline(
        termination["limit_core_h"],
        color=orange,
        linestyle="--",
        linewidth=1.0,
        label="100 core·h cap",
    )
    ax_cost.set(
        xscale="log",
        yscale="log",
        xlabel="retained dimension Dc",
        ylabel="actual / projected core·h",
        title="Budget geometry",
    )
    ax_cost.legend(frameon=False)

    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(True, which="major", alpha=0.18, linewidth=0.6)

    fig.suptitle("2D Ising at Tc — baseline single-layer LTRG redo", fontsize=10.5)
    fig.savefig(CELL_DIR / "ladder.png", dpi=300, bbox_inches="tight")
    fig.savefig(CELL_DIR / "ladder.pdf", bbox_inches="tight")


if __name__ == "__main__":
    main()
