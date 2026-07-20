#!/usr/bin/env python3
"""Emit an L-shaped frontier grid plan (avoids the costly small-deltau/large-N_wlk
corner that made the L=254 round need >3 h chains).

Grid, all at fixed imaginary-time budget beta_total = beta_eq + beta_meas:
  * Trotter edge : deltau in {0.1, 0.05, 0.025} at N_wlk=100  -> a*deltau^2 slope
  * walker edge  : N_wlk  in {200, 400}        at deltau=0.1  -> b/N_wlk slope
  (the deltau=0.1,N_wlk=100 point is shared, so 5 distinct points)

Blocks are laid out to hold block-imaginary-time (N_blksteps*deltau) fixed at ~8
across the deltau line (the banked decorrelation target) and to hold beta_eq /
beta_meas fixed across every chain, so the mixed-estimator energy of every point
is measured at the same projection depth.  Each point is replicated SEEDS times;
per-point averaging + a 2D (deltau^2, 1/N_wlk) fit gives e0 at deltau->0,
N_wlk->inf.  usage: build_frontier_plan.py L SEEDS BETA_EQ BETA_MEAS > plan.json
"""
import json
import sys

BLOCK_BETA = 8.0   # N_blksteps*deltau; banked decorrelation target (tau_int~1 block)


def main(L, seeds, beta_eq, beta_meas):
    points = [(0.1, 100), (0.05, 100), (0.025, 100), (0.1, 200), (0.1, 400)]
    cells = []
    for deltau, n_wlk in points:
        n_blksteps = round(BLOCK_BETA / deltau)          # block-beta fixed at ~8
        n_eqblk = max(1, round(beta_eq / (n_blksteps * deltau)))
        n_blk = max(1, round(beta_meas / (n_blksteps * deltau)))
        for s in range(seeds):
            seed = 27000000 + L * 10000 + int(deltau * 1000) * 10 + n_wlk + s
            cells.append({
                "L": L, "deltau": deltau, "N_wlk": n_wlk,
                "N_blksteps": n_blksteps, "N_eqblk": n_eqblk, "N_blk": n_blk,
                "seed": seed,
            })
    plan = {
        "run_id": f"hubbard-1d-lieb-wu--qmc-L{L}-frontier",
        "role": "frontier",
        "cells": cells,
    }
    json.dump(plan, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    L = int(sys.argv[1])
    seeds = int(sys.argv[2])
    beta_eq = float(sys.argv[3])
    beta_meas = float(sys.argv[4])
    main(L, seeds, beta_eq, beta_meas)
