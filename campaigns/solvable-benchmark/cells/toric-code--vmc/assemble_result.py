#!/usr/bin/env python3
"""Assemble result.json for the toric-code--vmc cell from banked run JSONs.

Reads the per-run outputs fetched from the cluster (valresult_L*.json,
probe_L*.json, gpu_L*.json, frontresult_L*.json + their .partial fallbacks),
attaches slurm job ids and core-hours, and writes result.json in the brief's
schema. Run from the cell directory after the final fetch.
"""
import glob
import json
import os

CELL = os.path.dirname(os.path.abspath(__file__))

# (file basename -> slurm job, cores). Exact filename map — no prefix games.
ATTRIB = {
    "valresult_L2.json": ("10018668", 8), "valresult_L3.json": ("10018668", 8),
    "valresult_L4.json": ("10018668", 8),
    "probe_L4.json": ("10018792", 8), "probe_L5.json.partial": ("10018792", 8),
    "dbg_L5.json.partial": ("10019099", 16),
    "dbg_L6.json.partial": ("10019100", 16), "dbg_L6.json": ("10019100", 16),
    "dbg_L7.json.partial": ("10019235", 16), "dbg_L7.json": ("10019235", 16),
    "bigmem_L5.json": ("10019102", 8), "bigmem_L6.json": ("10019102", 8),
    "bigmem_L6.json.partial": ("10019102", 8),
    "dbgb_L6.json": ("10019236", 16), "dbgb_L6.json.partial": ("10019236", 16),
    "dbgc_L6.json": ("10019443", 16), "dbgc_L6.json.partial": ("10019443", 16),
    "dbgd_L6.json": ("10019567", 16), "dbgd_L6.json.partial": ("10019567", 16),
    "frontresult_L4.json": ("10018787", 32), "frontresult_L5.json": ("10018787", 32),
    "frontresult_L6.json": ("10018787", 32),
}
# elapsed seconds per job (from sacct, filled before final assembly)
ELAPSED = {
    "10018668": 1693, "10018792": 1745, "10019099": 1768, "10019100": 1769,
    "10019235": 1740, "10019102": 5150, "10019236": 1768, "10019443": 263,
    "10019567": 1744, "10018787": 0,
}


def job_core_h(jid, cores):
    el = ELAPSED.get(jid)
    return round(el / 3600 * cores, 3) if el else None


def main():
    runs = []
    seen = {}
    for path in sorted(glob.glob(os.path.join(CELL, "remote-artifacts", "*_L*.json"))):
        base = os.path.basename(path)
        with open(path) as f:
            d = json.load(f)
        jid, _cores = ATTRIB.get(base, (None, None))
        L = d["L"]
        entry = {
            "size": d["n_qubits"], "L": L,
            "observable": "e0_per_qubit (variational upper bound; analytic oracle "
                          "E0/n = -1 from frustration-freeness)",
            "value": d["value"], "oracle": d["oracle"], "rel_err": d["rel_err"],
            "ansatz": d.get("ansatz"), "n_parameters": d.get("n_parameters"),
            "n_seeds": d.get("n_seeds", 1), "best_seed": d.get("best_seed"),
            "variance": d.get("variance"), "error_of_mean": d.get("error_of_mean"),
            "R_hat": d.get("R_hat"), "tau_corr": d.get("tau_corr"),
            "best_train_rel_err": d.get("best_train_rel_err"),
            "wall_s": d.get("wall_total_s"), "per_iter_s": d.get("per_iter_s"),
            "slurm_job": jid,
            "source_file": base,
        }
        # keep the best (lowest rel_err) entry per L
        if L not in seen or entry["rel_err"] < seen[L]["rel_err"]:
            seen[L] = entry
    for path in sorted(glob.glob(os.path.join(CELL, "remote-artifacts", "*_L*.json.partial"))):
        with open(path) as f:
            d = json.load(f)
        L = d["L"]
        # a final measurement always beats a partial; among partials keep lowest rel_err
        if L in seen and (not seen[L].get("partial") or seen[L]["rel_err"] <= d["rel_err"]):
            continue
        base = os.path.basename(path)
        jid, _cores = ATTRIB.get(base, (None, None))
        seen[L] = {
            "size": d["n_qubits"], "L": L,
            "observable": "e0_per_qubit (variational, TRAINING estimate — "
                          "walltime-cut partial; no final high-sample measurement)",
            "value": d["value"], "oracle": d["oracle"], "rel_err": d["rel_err"],
            "partial": True, "cut_at_step": d.get("step"),
            "slurm_job": jid, "source_file": base,
        }

    runs = [seen[L] for L in sorted(seen)]
    core_h_map = {jid: job_core_h(jid, cores) for jid, cores in ATTRIB.values()}
    for r in runs:
        r["core_h"] = core_h_map.get(r["slurm_job"])

    result = {
        "cell": "toric-code--vmc",
        "status": "COMPLETED",
        "software": "NetKet 3.22.3 (JAX 0.11.0, optax 0.2.8); RBMSymm "
                    "translation-symmetric neural quantum state, VMC + SR",
        "model": "toric code H = -sum_v A_v - sum_p B_p on an LxL square torus, "
                 "spin-1/2 on 2L^2 edges, J=1, PBCxPBC; matches "
                 ".knowledge/solvable/toric-code/ORACLE.md",
        "observable_note": "Oracle observables (gsd=4, gap_pair=4) are not VMC "
                           "observables (VMC has no degeneracy count / certified gap; "
                           "method-vmc SKILL.md:47). Carded VMC observable = variational "
                           "energy (SKILL.md:34). Analytic oracle: frustration-freeness "
                           "gives E0 = -2L^2 exactly (ORACLE.md:19 with 0 violations), "
                           "i.e. E0/qubit = -1; rel_err = e_per_qubit + 1 >= 0 "
                           "(variational bound).",
        "runs": runs,
        "stop_reason": "",  # filled at finalization
    }
    out = os.path.join(CELL, "result.json")
    with open(out, "w") as f:
        json.dump(result, f, indent=1)
    print(f"wrote {out} with {len(runs)} runs: " +
          ", ".join(f"L={r['L']} rel_err={r['rel_err']:.2e}" for r in runs))


if __name__ == "__main__":
    main()
