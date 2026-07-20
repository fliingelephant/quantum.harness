#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import numpy as np


ORACLE = -0.5737293678984545
CELL = "hubbard-1d-lieb-wu--qmc"
ROOT = Path(__file__).resolve().parents[4]


def variants(manifest):
    data = manifest["variants"]
    return data if isinstance(data, list) else [data]


def fit_manifest(path):
    manifest = json.loads(path.read_text())
    rows = variants(manifest)
    x = np.array([[1.0, row["deltau"] ** 2, 1.0 / row["N_wlk"]] for row in rows])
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
    return {
        "L": int(manifest["L"]),
        "manifest": str(path.relative_to(ROOT)),
        "role": manifest["role"],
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
            "n_variants": len(rows),
        },
    }


parser = argparse.ArgumentParser()
parser.add_argument("manifests", nargs="+")
parser.add_argument("--output", required=True)
args = parser.parse_args()

fits = sorted((fit_manifest(ROOT / path) for path in args.manifests), key=lambda row: row["L"])
payload = {
    "cell": CELL,
    "oracle": ORACLE,
    "fit_axes": ["deltau^2", "1/N_wlk"],
    "sizes": fits,
}
if len(fits) >= 3:
    asymptotic = fits[-min(4, len(fits)):]
    x = np.array([[1.0, 1.0 / row["L"] ** 2] for row in asymptotic])
    y = np.array([row["estimate"] for row in asymptotic])
    sigma = np.array([row["sigma"] for row in asymptotic])
    weight = np.diag(1.0 / sigma**2)
    covariance = np.linalg.inv(x.T @ weight @ x)
    beta = covariance @ x.T @ weight @ y
    residual = y - x @ beta
    dof = len(y) - len(beta)
    chi2 = float(residual.T @ weight @ residual)
    reduced_chi2 = chi2 / dof
    covariance *= max(1.0, reduced_chi2)
    payload["finite_size_fit"] = {
        "form": "e0(L) = e0_infinity + a/L^2",
        "sizes": [row["L"] for row in asymptotic],
        "e0_infinity": float(beta[0]),
        "sigma": float(np.sqrt(covariance[0, 0])),
        "inverse_size2_coefficient": float(beta[1]),
        "chi2": chi2,
        "dof": dof,
        "reduced_chi2": reduced_chi2,
        "oracle": ORACLE,
        "rel_err": abs(float(beta[0]) - ORACLE) / abs(ORACLE),
    }
output = Path(args.output)
output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
for row in fits:
    print(
        f"L={row['L']} estimate={row['estimate']:.16g} sigma={row['sigma']:.8g} "
        f"rel_err={row['rel_err']:.8g} max_tau={row['diagnostics']['max_tau_int_blocks']:.6g} "
        f"max_drift_z={row['diagnostics']['max_drift_z']:.6g}",
        flush=True,
    )
if "finite_size_fit" in payload:
    fit = payload["finite_size_fit"]
    print(
        f"L->infinity estimate={fit['e0_infinity']:.16g} sigma={fit['sigma']:.8g} "
        f"rel_err={fit['rel_err']:.8g} sizes={fit['sizes']}",
        flush=True,
    )
