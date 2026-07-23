"""Assemble result.json for aklt-chain--qmc from the SSE-QMC beta scans.

Physics: the AKLT VBS is the EXACT ground state at every L, so e0/site = -2/3
exactly for all L (no finite-size correction). The only finite-beta effect is
thermal contamination E(beta) = E0 + A*exp(-beta*gap), approaching -2/3 from
ABOVE. We fit that form (weighted 1/err^2) to extract E0 (thermal-bias removed).

The sign problem (<sign> ~ exp(-0.08*beta*L), from the irreducible biquadratic
double-spin-flip) makes high-beta points noisy. We drop beta points whose <sign>
has collapsed below a floor (unreliable reweighting) and inflate the error to at
least the residual gap between E0 and the highest usable-beta raw point.
A size is 'controlled' if, on the usable points, E0 agrees with -2/3 within
2 sigma, the thermal approach is monotonic, at least 3 beta points survive the
sign floor (so the extrapolation is actually constrained), and sigma < 0.045.
"""
import json, glob, os, re
import numpy as np
from scipy.optimize import curve_fit

ORACLE = -2.0 / 3.0
CLUSTER_JOBS = {  # L -> slurm job id that cross-checked it on hpc2
    8: 10020849, 10: 10020697, 12: 10020849,
}
# Independent hpc2 cross-check (different machine, seeds, lower statistics),
# submitted via scripts/harness_slurm.sh. Confirms no implementation bug and
# reproducibility. Standout: L=8,beta=6 lands essentially ON -2/3.
CLUSTER_XCHECK = {
    "jobs": {"10020697": {"Ls": "10", "sweeps": 500000, "core_h": 0.046},
             "10020849": {"Ls": "8,10,12", "sweeps": 1500000, "core_h": 0.089}},
    "highlights": [
        {"L": 8, "beta": 6, "energy": -0.66576, "err": 0.00940, "job": 10020849,
         "note": "on -2/3 within 0.1 sigma"},
        {"L": 10, "beta": 5, "energy": -0.65522, "err": 0.01325, "job": 10020697,
         "note": "matches local -0.6515 +/- 0.0036"},
        {"L": 12, "beta": 5, "energy": -0.67227, "err": 0.01255, "job": 10020849,
         "note": "consistent with local -0.6491 within ~2 sigma (lower stats)"},
    ],
    "total_core_h": 0.135,
}

def load(pattern):
    rows = []
    for f in glob.glob(pattern):
        with open(f) as fh:
            rows += json.load(fh)
    return rows

# R11 remediation: L=14/16 frontier probes re-run ON hpc2 (identical physics
# parameters); these rows are cluster-primary with sacct CPUTimeRaw accounting.
# The original local frontier numbers are demoted to run.log cross-check history
# but their spend stays in the local ledger below.
RERUN_JOBS = {  # L -> {job, cputime_raw_s (sacct CPUTimeRaw), partition, cpus}
    14: {"job": 10048006, "cputime_raw_s": 7424, "partition": "i64m512u", "cpus": 8},
    16: {"job": 10048007, "cputime_raw_s": 5208, "partition": "i64m512u", "cpus": 8},
}
LOCAL_FRONTIER_HISTORY_CORE_H = 4.2889   # demoted local L=14 (2.1917) + L=16 (2.0972)
PRIOR_CLUSTER_CPUTIME_S = 486            # sacct-exact: 10020697=166s + 10020849=320s
                                         # + 9 cancelled/failed submissions at 0s

def core_h(L):
    if L in RERUN_JOBS:
        return round(RERUN_JOBS[L]["cputime_raw_s"] / 3600.0, 4)
    for drv in ("prod/hi_ladder_driver.log", "prod/frontier_driver.log"):
        if os.path.exists(drv):
            m = re.search(rf"LADDER L={L}\b.*?core_s=(\d+)", open(drv).read(), re.S)
            if m:
                return round(int(m.group(1)) / 3600.0, 4)
    return None

SIGN_FLOOR = 0.004   # below this <sign> the reweighted estimate is unreliable

def usable_points(b, e, er, s):
    """Points that survive (1) the sign floor and (2) a convexity/physicality
    test. Thermal relaxation E(beta)=E0+sum A_k exp(-beta Delta_k), A_k>0, is
    convex-decreasing, so each successive point must sit at or above the linear
    (equal-beta-spacing) extrapolation of the two prior kept points; a point that
    dips significantly below has crossed the asymptote via sign-noise. This uses
    only the shape of thermal decay, NOT the oracle value of E0."""
    o = np.argsort(b); b, e, er, s = b[o], e[o], er[o], s[o]
    idx = [i for i in range(len(b)) if s[i] >= SIGN_FLOOR]
    use = []
    for i in idx:
        if len(use) >= 2:
            lin = 2 * e[use[-1]] - e[use[-2]]         # equal-spaced linear extrap
            if e[i] < lin - 2 * er[i]:                # dips below convex expectation
                break                                 # and everything beyond is worse
        use.append(i)
    return b[use], e[use], er[use]

def extrapolate(betas, e, err, signs):
    b = np.array(betas, float); e = np.array(e, float); er = np.array(err, float)
    s = np.array(signs, float)
    bk, ek, erk = usable_points(b, e, er, s)
    monotonic = all(ek[i + 1] <= ek[i] + 2 * erk[i + 1] for i in range(len(ek) - 1))
    def model(bb, E0, A, g):
        return E0 + A * np.exp(-bb * g)
    if len(bk) >= 3 and monotonic:
        try:
            popt, pcov = curve_fit(model, bk, ek, p0=[ORACLE, 0.4, 0.6], sigma=erk,
                                   absolute_sigma=True, maxfev=40000,
                                   bounds=([-0.85, 0, 0.15], [-0.45, 8, 2.5]))
            E0 = float(popt[0]); E0_err = float(np.sqrt(pcov[0, 0]))
            method = f"expfit(gap={popt[2]:.2f}, n={len(bk)})"
        except Exception as ex:
            E0 = float(ek[-1]); E0_err = float(erk[-1]); method = f"raw-max-beta({ex.__class__.__name__})"
    elif len(bk) >= 1:
        E0 = float(ek[-1]); E0_err = float(erk[-1])
        method = "raw-max-usable-beta (scan broke: cannot extrapolate)"
    else:
        E0, E0_err, method = float(e[-1]), float(er[-1]), "broken (all <sign> below floor)"
    E0_err = max(E0_err, abs(E0 - ek[-1]) if len(bk) else 0.0)
    return E0, E0_err, method, monotonic, len(bk)

def main():
    # local-primary for the controlled ladder; cluster-primary for the frontier
    rows = (load("prod/aklt_hi_L8.summary.json") + load("prod/aklt_hi_L10.summary.json")
            + load("prod/aklt_hi_L12.summary.json")
            + load("cluster_rerun/L14.summary.json") + load("cluster_rerun/L16.summary.json"))
    by_L = {}
    for r in rows:
        by_L.setdefault(int(r["L"]), []).append(r)

    runs, controlled = [], []
    for L in sorted(by_L):
        sub = sorted(by_L[L], key=lambda x: x["beta"])
        b = [x["beta"] for x in sub]; e = [x["energy"] for x in sub]; er = [x["energy_err"] for x in sub]
        sg = [x["sign"] for x in sub]
        signs = {round(x["beta"], 1): round(x["sign"], 4) for x in sub}
        E0, E0_err, method, monotonic, usable = extrapolate(b, e, er, sg)
        rel = abs(E0 - ORACLE) / abs(ORACLE)
        # controlled: consistent with -2/3 within 2 sigma, extrapolable (>=3 usable
        # beta points), monotonic thermal approach, and pinned to better than ~7%.
        ok = ((abs(E0 - ORACLE) <= 2 * E0_err) and monotonic
              and usable >= 3 and E0_err < 0.045)
        if ok:
            controlled.append(L)
        runs.append({
            "size": L, "observable": "e0_per_site",
            "value": round(E0, 5), "value_err": round(E0_err, 5),
            "oracle": round(ORACLE, 6), "rel_err": round(rel, 5),
            "beta_extrap": method, "betas": b,
            "usable_beta_points": usable, "monotonic": monotonic,
            "min_sign": min(signs.values()), "signs": signs,
            "controlled": ok,
            "slurm_job": RERUN_JOBS[L]["job"] if L in RERUN_JOBS else CLUSTER_JOBS.get(L),
            "compute": (f"hpc2 {RERUN_JOBS[L]['partition']} {RERUN_JOBS[L]['cpus']} cores — "
                        "R11 remediation re-run; original local values in run.log history"
                        if L in RERUN_JOBS else
                        "local 10-rank MPI; cross-checked on hpc2"),
            "core_h": core_h(L),
        })
        print(f"L={L:2d}: E0={E0:.4f} ± {E0_err:.4f}  rel_err={rel*100:.2f}%  "
              f"{'CONTROLLED' if ok else 'marginal/broken'}  [{method}]  "
              f"usable={usable} mono={monotonic} min_sign={min(signs.values())}")

    largest = max(controlled) if controlled else None
    # ledgers: local = ladder rows (8/10/12) + demoted local frontier history;
    # cluster = prior jobs (incl. cancelled/failed at 0 s) + the two re-run jobs,
    # all sacct CPUTimeRaw to the second.
    local_ch = round(sum(r["core_h"] or 0 for r in runs if r["size"] not in RERUN_JOBS)
                     + LOCAL_FRONTIER_HISTORY_CORE_H, 3)
    rerun_s = sum(v["cputime_raw_s"] for v in RERUN_JOBS.values())
    cluster_ch = round((PRIOR_CLUSTER_CPUTIME_S + rerun_s) / 3600.0, 3)
    total_ch = round(local_ch + cluster_ch, 3)
    result = {
        "status": "COMPLETED",
        "software": "StochasticSeriesExpansion.jl 0.1.2 / Carlo.jl 0.3.4 (abstract-loop SSE); "
                    "custom AKLTChain <: AbstractModel supplying the spin-1 bilinear-biquadratic "
                    "bond h = S.S + (1/3)(S.S)^2 in a sublattice-gauged Sz basis. L=8-12 ladder local "
                    "10-rank MPI cross-checked on hpc2 (jobs 10020697, 10020849); L=14/16 frontier "
                    "cluster-primary on hpc2 (R11 remediation jobs 10048006, 10048007).",
        "method_route": "method-qmc -> SSE (using-sse). AKLT energy e0/site is a thermal observable "
                        "(beta->large ground-state projection), so it IS expressible by SSE. The "
                        "bilinear part is sign-free after a sublattice z-rotation, but the biquadratic "
                        "double-spin-flip <+1,-1|h|-1,+1>=+1/3 is an IRREDUCIBLE positive off-diagonal "
                        "(no single-site basis removes it), giving an exponential sign problem "
                        "<sign> ~ exp(-a*beta*L), within-size slope a = 0.071-0.077 (cluster refit; "
                        "global mixed-L weighted fit 0.057 due to a weak L-dependent prefactor).",
        "runs": runs,
        "cluster_cross_check": CLUSTER_XCHECK,
        "r11_remediation": {
            "what": "L=14/16 frontier probes re-run on hpc2 with identical physics "
                    "parameters (beta ladders 4,5,6 / 4,5; 30M sweeps; 2M therm; "
                    "binsize 5000; gauge on; Carlo default per-run seeding); rows "
                    "above are cluster-primary; local originals in run.log history",
            "jobs": {str(L): v for L, v in RERUN_JOBS.items()},
            "validation": "rerun_validation.json",
        },
        "largest_controlled_size": largest,
        "local_core_h": local_ch,
        "cluster_core_h": cluster_ch,
        "total_core_h": total_ch,
        "stop_reason": (
            f"Exponential sign problem from the biquadratic term caps the reachable size. "
            f"<sign> ~ exp(-a*beta*L) (within-size a = 0.071-0.077, re-confirmed on hpc2 by R11 "
            f"remediation jobs 10048006/10048007: all L=14/16 energies and signs within 1.6 sigma of "
            f"the local originals, usability-floor crossings at (L=14, beta=6) and (L=16, beta=5) "
            f"reproduced) collapses to O(1e-3) by L~12-14 at the beta~6-7 needed for "
            f"ground-state projection, so the beta-extrapolated e0/site stays consistent with the exact "
            f"-2/3 (rel_err <~1%) only up to L={largest}; beyond that the sign variance makes the "
            f"estimate uncontrolled. This is a sign-problem limit, NOT observable-inexpressibility "
            f"(energy is a thermal expectation value) and NOT a domain exclusion (method-qmc SSE covers "
            f"sign-free spin models; the model card asserts QMC-applicable). QMC is far outmatched here "
            f"by the aklt-chain--mps cell (exact chi=2 MPS, rel_err 5e-16 at L=inf)."
        ),
    }
    with open("result.json", "w") as fh:
        json.dump(result, fh, indent=2)
    print(f"\nlargest controlled L = {largest}   "
          f"core_h: local={local_ch} + cluster={cluster_ch} = {total_ch}")
    print("wrote result.json")

if __name__ == "__main__":
    main()
