#!/usr/bin/env python3
"""Generate a wide-array run_dir (run_spec.json + per-chain configs) from a plan.

Each plan cell is ONE independent CPMC-Lab chain = one Slurm array task = one
config with a single variant. This generalizes submit_wide.sh's fixed modes so a
round can carry an arbitrary per-chain (L, deltau, N_wlk, block, seed) layout —
needed for multi-L calibration and for an unbalanced frontier grid where the
small-deltau / large-N_wlk corner is dropped to respect the 3 h wall cap.

Plan JSON:
  {"run_id": "...", "role": "...",
   "cells": [{"L":126,"deltau":0.05,"N_wlk":100,"N_blksteps":50,
              "N_eqblk":6,"N_blk":18,"seed":41260001}, ...]}

Writes results/<run_id>/{run_spec.json, configs/L<L>-c<NNN>.json} and prints the
task count.  Reuses the committed hubbard_cpmc_driver.m / runner unchanged.
"""
import json
import pathlib
import sys

BASE_COMMIT = "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"


def main(plan_path):
    plan = json.loads(pathlib.Path(plan_path).read_text())
    run_id = plan["run_id"]
    role = plan["role"]
    run_dir = pathlib.Path("results") / run_id
    (run_dir / "configs").mkdir(parents=True, exist_ok=True)

    cells = []
    for index, c in enumerate(plan["cells"], start=1):
        L = int(c["L"])
        if L % 4 != 2:
            raise SystemExit(f"L={L} breaks the closed-shell L=4n+2 subsequence")
        variant = {
            "deltau": float(c["deltau"]),
            "N_wlk": int(c["N_wlk"]),
            "N_blksteps": int(c["N_blksteps"]),
            "N_eqblk": int(c["N_eqblk"]),
            "N_blk": int(c["N_blk"]),
            "itv_modsvd": int(c.get("itv_modsvd", 5)),
            "itv_pc": int(c.get("itv_pc", 10)),
            "itv_Em": int(c.get("itv_Em", 10)),
            "seed": int(c["seed"]),
        }
        cell_id = f"L{L}-c{index:03d}"
        config = run_dir / "configs" / f"{cell_id}.json"
        config.write_text(json.dumps(
            {"L": L, "role": role, "variants": [variant]},
            indent=2, sort_keys=True) + "\n")
        cells.append({"cell_id": cell_id,
                      "params": {"L": L, "config": str(config)}})

    (run_dir / "run_spec.json").write_text(json.dumps({
        "run_id": run_id,
        "run_dir": str(run_dir),
        "settings": {
            "method": "CPMC/AFQMC",
            "software": "CPMC-Lab 2.0",
            "parallelism": "one independent CPMC chain per one-core Slurm array task",
        },
        "provenance": {"base_commit": BASE_COMMIT},
        "cells": cells,
    }, indent=2, sort_keys=True) + "\n")
    print(len(cells))


if __name__ == "__main__":
    main(sys.argv[1])
