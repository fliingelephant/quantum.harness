#!/usr/bin/env python3
"""assemble_result.py — build result.json for the toric-code x polyopt cell from
fetched per-L manifests (results/<run>/manifest-L<L>.json) plus a hand-kept runs
ledger (core_h, slurm_job, partition) in runs_ledger.json.

Observable: e0 = E/(2L^2) per-qubit certified lower bound; analytic oracle -1.
Usage: assemble_result.py            # scans ./manifests/*.json + runs_ledger.json
"""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ORACLE = -1.0


def load_manifests():
    out = {}
    for path in sorted(glob.glob(os.path.join(HERE, "manifests", "manifest-L*.json"))):
        with open(path) as f:
            m = json.load(f)
        out[(m["size"], m.get("order"), m.get("cs_algo"), m.get("ts_algo"))] = m
    return out


def main():
    ledger_path = os.path.join(HERE, "runs_ledger.json")
    ledger = json.load(open(ledger_path)) if os.path.exists(ledger_path) else {}
    manifests = load_manifests()

    runs = []
    for key, m in manifests.items():
        L = m["size"]
        val = m["e0_lb_per_qubit"]
        rel = abs(val - ORACLE) / abs(ORACLE)
        led = ledger.get(str(L), ledger.get(f"L{L}", {}))
        runs.append({
            "size": L,
            "qubits": m["qubits"],
            "observable": "e0_lower_bound_per_qubit",
            "value": val,
            "oracle": ORACLE,
            "rel_err": rel,
            "slurm_job": led.get("slurm_job"),
            "core_h": led.get("core_h"),
            "order": m["order"],
            "cs_algo": m.get("cs_algo"), "ts_algo": m.get("ts_algo"),
            "termination_status": m["termination_status"],
            "valid_bound": m["valid_bound"],
            "moment_matrix_max_block": m["moment_matrix_max_block"],
            "clique_count": m["clique_count"],
            "assembly_s": m["assembly_s"],
            "solve_wall_s": m["solve_wall_s"],
        })
    runs.sort(key=lambda r: (r["size"], r.get("order")))

    runs += ledger.get("_failed_runs", [])
    result = {
        "status": "COMPLETED",
        "software": "NCTSSoS.jl main (v0.1.0) + Clarabel 0.11.1 on Julia 1.12.6",
        "method_route": "moment-SOHS (NPA) hierarchy dual side, Pauli algebra, order 2, correlative(MF)+term(MMD) sparsity, kernel fusion (moment_relax+solve_sdp on the compute_sparsity probe output)",
        "observable_def": "e0 = E/(2L^2) ground-state energy per qubit; certified LOWER bound. Toric code H=-sum A_v-sum B_p on LxL torus (qubits on edges, PBCxPBC), matching .knowledge/solvable/toric-code/oracle.py geometry. Oracle's gsd/gap_pair are size-independent counting constants, not SDP observables; e0 is the polyopt-expressible benchmark (brief-sanctioned analytic oracle).",
        "oracle_def": "analytic e0 = -1: frustration-free commuting stabilizers, ground state saturates every A_v=B_p=+1, so E0=-(#stars+#plaq)=-2L^2 and e0=-1 exactly. rel_err=|value-oracle|/|oracle|.",
        "runs": runs,
        "total_core_h": ledger.get("_total_core_h"),
        "stop_reason": ledger.get("_stop_reason", "TBD"),
    }
    with open(os.path.join(HERE, "result.json"), "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(f"wrote result.json with {len(runs)} runs, total_core_h={result['total_core_h']}")
    for r in runs:
        if r.get("value") is None:
            print(f"  [{r['termination_status'].split(' ')[0]}] job={r['slurm_job']} core_h={r['core_h']} ({r['run']})")
            continue
        print(f"  L={r['size']:>4} n={r['qubits']:>6} e0_lb={r['value']:.10f} rel_err={r['rel_err']:.3e} "
              f"maxblk={r['moment_matrix_max_block']} asm={r['assembly_s']:.1f}s solve={r['solve_wall_s']:.1f}s "
              f"job={r['slurm_job']} core_h={r['core_h']}")


if __name__ == "__main__":
    main()
