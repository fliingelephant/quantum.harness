#!/usr/bin/env python3
"""Assemble the cell result.json + worker-report.md.

Banked verification runs (L=6,14,30,62) come from the reused ladder-data.json
(their deltau->0, 1/N_wlk->0 extrapolated e0 vs the Lieb-Wu oracle).  The new
frontier run comes from this round's aggregate.json.  core_h for each run is
passed in (sacct CPUTimeRAW/3600).  usage:

  finalize.py --frontier results/<run>/aggregate.json \
              --frontier-job <id> --frontier-coreh <h> \
              --round-coreh <total core-h spent THIS round> \
              --status COMPLETED --stop-reason "..."
"""
import argparse
import json
from pathlib import Path

CELL = "hubbard-1d-lieb-wu--qmc"
ORACLE = -0.5737293678984545
SOFTWARE = ("official CPMC-Lab 2.0 MATLAB package (MATLAB R2023b); "
            "ground-state constrained-path auxiliary-field QMC, mixed energy estimator, "
            "free-electron RHF trial")
# banked jobs (prior rounds, reused; single-core narrow geometry, now retired)
BANKED_JOB = {6: 10008486, 14: 10008596, 30: 10008671, 62: 10008990}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frontier", required=True)
    ap.add_argument("--frontier-job", required=True)
    ap.add_argument("--frontier-coreh", type=float, required=True)
    ap.add_argument("--round-coreh", type=float, required=True)
    ap.add_argument("--banked-coreh", default="", help="L:coreh,... for banked runs")
    ap.add_argument("--status", default="COMPLETED")
    ap.add_argument("--stop-reason", required=True)
    a = ap.parse_args()

    cell_dir = Path(__file__).resolve().parent
    ladder = json.loads((cell_dir / "ladder-data.json").read_text())
    banked_coreh = {}
    for tok in filter(None, a.banked_coreh.split(",")):
        L, h = tok.split(":")
        banked_coreh[int(L)] = float(h)

    runs = []
    for row in sorted(ladder["sizes"], key=lambda r: r["L"]):
        L = int(row["L"])
        runs.append({
            "size": L, "observable": "e0_per_site",
            "value": row["estimate"], "oracle": ORACLE, "rel_err": row["rel_err"],
            "slurm_job": BANKED_JOB.get(L), "core_h": banked_coreh.get(L),
            "sigma": row["sigma"], "role": "banked-verification",
            "extrapolation": "deltau^2 & 1/N_wlk to zero",
        })

    fr = json.loads(Path(a.frontier).read_text())
    runs.append({
        "size": fr["L"], "observable": "e0_per_site",
        "value": fr["e0_extrapolated"], "oracle": ORACLE, "rel_err": fr["rel_err"],
        "slurm_job": a.frontier_job, "core_h": a.frontier_coreh,
        "sigma": fr["sigma"], "role": "frontier",
        "extrapolation": "L-shaped grid; deltau^2 & 1/N_wlk to zero; late-block projection control",
        "max_drift_z": fr["max_drift_z"], "chi2_dof": fr["fit"]["chi2"] / fr["fit"]["dof"],
    })

    payload = {
        "status": a.status, "software": SOFTWARE, "cell": CELL,
        "method_route": "ground-state constrained-path AFQMC (CPMC)",
        "hamiltonian": "-t sum_<ij>,s (c^dag c + h.c.) + U sum_i n_up n_dn; t=1, U=4, half filling, PBC",
        "observable_note": ("e0 = E/N per site; finite-L PBC CPMC compared to the Lieb-Wu "
                            "thermodynamic oracle -0.5737294. Finite-size offset ~1/L^2 -> "
                            "largest L is the tightest benchmark."),
        "runs": runs,
        "largest_size": max(r["size"] for r in runs),
        "round_core_h": a.round_coreh,
        "stop_reason": a.stop_reason,
    }
    (cell_dir / "result.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({"status": a.status, "largest": payload["largest_size"],
                      "round_core_h": a.round_coreh,
                      "frontier_rel_err": fr["rel_err"]}, indent=2))


if __name__ == "__main__":
    main()
