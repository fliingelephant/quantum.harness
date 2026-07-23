#!/usr/bin/env python3
"""Assemble result.json for ising-2d-onsager--mcrg from fetched manifests +
sacct rows. Run after the production manifest is fetched:
    python3 assemble_result.py
Reads results/val-L81/*.manifest.json, results/prod-L6561/manifest.json,
and the embedded sacct-exact core-hour ledger (verified against sacct).
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
EXACT = {"y_t": 1.0, "y_h": 1.875, "beta_exponent": 0.125}

# sacct CPUTimeRaw seconds, verified 2026-07-21 (JobID -> [state, raw_s])
SACCT = {
    10007333: ["COMPLETED", 7248], 10007454: ["COMPLETED", 464],
    10007461: ["COMPLETED", 4296], 10007487: ["CANCELLED-before-start", 0],
    10007837: ["FAILED", 8], 10007839: ["COMPLETED", 28],
    10007843: ["CANCELLED-after-running", 78944],
    10015566: ["CANCELLED-before-start", 0],
    10024185: ["CANCELLED-before-start", 0], 10024253: ["COMPLETED", 4592],
    10024373: ["CANCELLED-before-start", 0],
    10024374: ["COMPLETED", 328448],  # verified: 32 CPUs x ElapsedRaw 10264 s
}


def obs_list(m, names):
    out = []
    for name in names:
        o = m["observables"][name]
        exact = o.get("exact")
        if exact is None or exact != exact:
            exact = EXACT.get(name)
        rel = (abs(o["value"] - exact) / abs(exact)
               if exact not in (None, 0) and exact == exact else None)
        out.append({"name": name, "value": o["value"], "oracle": exact,
                    "rel_err": rel, "sigma": o["sigma"]})
    return out


def main():
    val_kc = json.load(open(HERE / "results/val-L81/L81-kc.manifest.json"))
    val_t2 = json.load(open(HERE / "results/val-L81/L81-T2.manifest.json"))
    prod = json.load(open(HERE / "results/prod-L6561/manifest.json"))
    raw_prod = SACCT[10024374][1]
    assert raw_prod is not None, "fill SACCT[10024374] from sacct first"

    prod_obs = obs_list(prod, ("y_h", "y_t", "beta_exponent",
                               "internal_energy_per_site"))
    head = prod_obs[0]
    runs = [
        # ---- attempt 1 (pre-reset, variational-MCRG route; physics not
        # reused, accounting listed per campaign rule) ----
        *[{"size": 45 if "45" in n else (18 if "18" in n else 300),
           "observable": None, "value": None, "oracle": None, "rel_err": None,
           "slurm_job": j, "state": SACCT[j][0], "role": r,
           "core_h": SACCT[j][1] / 3600.0}
          for j, n, r in (
              (10007333, "L18", "attempt1 smoke"),
              (10007454, "L45", "attempt1 selftest"),
              (10007461, "L45", "attempt1 gpu-alloc smoke"),
              (10007487, "L45", "attempt1 gpu rung, cancelled in queue"),
              (10007837, "L45", "attempt1 env probe, FAILED at launch"),
              (10007839, "L45", "attempt1 2-core throughput probe"),
              (10007843, "L45", "attempt1 narrow-long production, killed by reset"),
              (10015566, "L300", "attempt1 wide probe, cancelled in queue"))],
        # ---- attempt 2 (Swendsen MCRG at exact Kc) ----
        {"size": 81, "observable": None, "value": None, "oracle": None,
         "rel_err": None, "slurm_job": 10024185, "state": SACCT[10024185][0],
         "role": "queue-abandoned duplicate of 10024253", "core_h": 0.0},
        {"size": 81, "observable": "internal_energy_per_site",
         "value": val_kc["observables"]["internal_energy_per_site"]["value"],
         "oracle": val_kc["observables"]["internal_energy_per_site"]["exact"],
         "rel_err": abs(
             val_kc["observables"]["internal_energy_per_site"]["value"]
             - val_kc["observables"]["internal_energy_per_site"]["exact"])
         / abs(val_kc["observables"]["internal_energy_per_site"]["exact"]),
         "slurm_job": 10024253, "state": "COMPLETED",
         "role": "oracle validation (L=81 at Kc and T=2) + rate smokes "
                 "(L=2187, L=6561)",
         "core_h": SACCT[10024253][1] / 3600.0,
         "obs": obs_list(val_kc, ("internal_energy_per_site", "y_h", "y_t",
                                  "beta_exponent"))
         + [dict(o, name=o["name"] + "_T2") for o in
            obs_list(val_t2, ("internal_energy_per_site",))]
         + [{"name": "abs_magnetization_T2",
             "value": val_t2["observables"]["abs_magnetization"]["value"],
             "oracle": 0.911319377877496,
             "rel_err": abs(val_t2["observables"]["abs_magnetization"]["value"]
                            - 0.911319377877496) / 0.911319377877496,
             "sigma": val_t2["observables"]["abs_magnetization"]["sigma"]}]},
        {"size": 6561, "observable": None, "value": None, "oracle": None,
         "rel_err": None, "slurm_job": 10024373,
         "state": SACCT[10024373][0],
         "role": "queue-abandoned duplicate of 10024374", "core_h": 0.0},
        {"size": 6561, "observable": head["name"], "value": head["value"],
         "oracle": head["oracle"], "rel_err": head["rel_err"],
         "slurm_job": 10024374, "state": SACCT[10024374][0],
         "role": "accepted largest-size rung (Swendsen MCRG, headline pair "
                 + str(prod["headline_pair"]) + ")",
         "core_h": raw_prod / 3600.0, "obs": prod_obs,
         "samples_total": prod["samples_total"],
         "pairs": [{"pair": p["pair"], "y_t": p["y_t"], "y_t_se": p["y_t_se"],
                    "y_h": p["y_h"], "y_h_se": p["y_h_se"]}
                   for p in prod["pairs"]]},
    ]
    total = sum(v[1] for v in SACCT.values())
    result = {
        "cell": "ising-2d-onsager--mcrg",
        "status": "COMPLETED",
        "software": ("from-scratch Python 3.11 + JAX 0.4.38 (jit 3-color "
                     "heat-bath sweep + blocked-operator measurement) with "
                     "numpy Wolff cluster kicks; walkers as processes"),
        "method_route": ("Swendsen MCRG at exact Kc (zero-bias limit of the "
                         "card's variational formulation): b=3 majority "
                         "blocking, 13 even + 5 odd operators, RG Jacobian "
                         "from fine-coarse/coarse-coarse covariances, "
                         "y = ln lambda / ln 3"),
        "runs": runs,
        "core_h_total_sacct": total / 3600.0,
        "core_h_attempt1": 90988 / 3600.0,
        "core_h_attempt2": (total - 90988) / 3600.0,
        "stop_reason": (
            "Largest-size goal met at L=6561=3^8 (43.0M spins), 27x the "
            "closed QMC sibling's L=256. Next b=3 rung L=19683: measured "
            "18.8 s/cycle scales ~9x (L^2) to ~170 s/cycle, so 150 "
            "thermalization cycles alone need ~7 h > the 3 h walltime cap "
            "- structurally infeasible under the per-run caps. Headline "
            "y_h rel_err 5.3e-5 is already truncation+statistics converged "
            "(pairs (2,3)-(5,6) plateau), so refinement spend was declined; "
            "~82.2 core.h of the 200 fuse left unspent."),
    }
    (HERE / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"status": result["status"],
                      "core_h_total": result["core_h_total_sacct"],
                      "headline": head}, indent=2))


if __name__ == "__main__":
    main()
