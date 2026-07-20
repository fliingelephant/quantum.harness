#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import numpy as np


ORACLE = -0.5737293678984545


parser = argparse.ArgumentParser()
parser.add_argument("run_dir", type=Path)
parser.add_argument("--output", required=True, type=Path)
args = parser.parse_args()

manifests = sorted(args.run_dir.glob("cells/*/manifest.json"))
rows = []
for path in manifests:
    manifest = json.loads(path.read_text())
    variants = manifest["variants"]
    rows.extend(variants if isinstance(variants, list) else [variants])
if len(rows) < 9:
    raise SystemExit(f"need at least the 3x3 bias grid; found {len(rows)} chains")

x = np.array([
    [1.0, row["deltau"] ** 2, 1.0 / row["N_wlk"]]
    for row in rows
])
y = np.array([row["e0_per_site"] for row in rows])
sigma = np.array([row["sigma_per_site"] for row in rows])
weight = np.diag(1.0 / sigma**2)
covariance = np.linalg.inv(x.T @ weight @ x)
beta = covariance @ x.T @ weight @ y
residual = y - x @ beta
dof = len(y) - len(beta)
chi2 = float(residual.T @ weight @ residual)
reduced_chi2 = chi2 / dof
covariance *= max(1.0, reduced_chi2)
estimate = float(beta[0])
estimate_sigma = float(np.sqrt(covariance[0, 0]))

payload = {
    "L": int(json.loads(manifests[0].read_text())["L"]),
    "n_chains": len(rows),
    "n_manifests": len(manifests),
    "estimate": estimate,
    "sigma": estimate_sigma,
    "oracle": ORACLE,
    "rel_err": abs(estimate - ORACLE) / abs(ORACLE),
    "fit": {
        "form": "e0 = intercept + a*deltau^2 + b/N_wlk",
        "deltau2_coefficient": float(beta[1]),
        "inverse_walker_coefficient": float(beta[2]),
        "chi2": chi2,
        "dof": dof,
        "reduced_chi2": reduced_chi2,
        "sigma_inflated_for_reduced_chi2": reduced_chi2 > 1.0,
    },
    "diagnostics": {
        "max_tau_int_blocks": max(row["tau_int_blocks"] for row in rows),
        "max_drift_z": max(row["drift_z"] for row in rows),
        "deltau_values": sorted({row["deltau"] for row in rows}),
        "walker_values": sorted({row["N_wlk"] for row in rows}),
    },
}
args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(
    f"L={payload['L']} chains={payload['n_chains']} "
    f"estimate={estimate:.16g} sigma={estimate_sigma:.8g} "
    f"rel_err={payload['rel_err']:.8g} max_tau={payload['diagnostics']['max_tau_int_blocks']:.6g} "
    f"max_drift_z={payload['diagnostics']['max_drift_z']:.6g}",
    flush=True,
)
