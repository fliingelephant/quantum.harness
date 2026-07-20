"""Assemble result.json for the hubbard-1d-lieb-wu--mf cell from fetched run data.

Inputs (in this dir): results/bench/bench.json, results/frontier/frontier.json,
and a sacct core-hours table passed inline. Emits result.json in the cell schema.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OBS = "ground_state_energy_per_site_e0"

# core-hours from sacct: AllocCPUS * ElapsedRaw / 3600
SACCT = {
    10016304: {"alloc_cpus": 128, "elapsed_s": 75},     # bench (validation + scaling)
    10016329: {"alloc_cpus": 64, "elapsed_s": None},    # frontier — filled below
}


def core_h(job):
    s = SACCT[job]
    return round(s["alloc_cpus"] * s["elapsed_s"] / 3600.0, 4)


def main(frontier_elapsed_s):
    SACCT[10016329]["elapsed_s"] = frontier_elapsed_s
    bench = json.load(open(HERE / "results/bench/bench.json"))
    front = json.load(open(HERE / "results/frontier/frontier.json"))

    # validation run: largest bench size (frozen bias, on-cluster bug gate)
    val = [v for v in bench["validation"] if v["L"] == 1_000_000_000][0]
    runs = [
        {"size": val["L"], "observable": OBS, "value": round(val["e_mf"], 12),
         "oracle": round(val["oracle"], 12), "rel_err": round(val["rel_err"], 8),
         "slurm_job": 10016304, "core_h": core_h(10016304),
         "role": "validation (bug gate + rate); e_MF frozen for L>~100"},
        {"size": front["L"], "observable": OBS, "value": round(front["e_mf"], 12),
         "oracle": round(front["oracle"], 12), "rel_err": round(front["rel_err"], 8),
         "slurm_job": 10016329, "core_h": core_h(10016329),
         "role": "largest size; full SDW-UHF self-consistent solve over the BZ mesh",
         "Delta": round(front["Delta"], 10), "n_iter": front["n_iter"],
         "gap_residual": front["gap_residual"]},
    ]
    total_core_h = round(sum(r["core_h"] for r in runs), 4)
    result = {
        "status": "COMPLETED",
        "software": "Python 3.12 + numpy 2.5.1 (cell-private uv venv); pure-numpy "
                    "momentum-space SDW unrestricted Hartree-Fock",
        "method_route": "momentum-space Néel/SDW unrestricted Hartree-Fock; the "
                        "Hubbard interaction is diagonalised into a 2x2 Bloch "
                        "problem per k, so the self-consistent field is a scalar "
                        "gap equation and the energy is an O(L) Brillouin-zone sum",
        "model": "hubbard-1d-lieb-wu", "method": "mf",
        "U": 4.0, "convention": "t=1, half filling, PBC; e0 = E/N",
        "runs": runs,
        "total_core_h": total_core_h,
        "cluster": "hpc2 (HKUST-GZ Phase II), a128m512u partition",
        "stop_reason": (
            "Reached the campaign frontier: full self-consistent SDW-UHF solved "
            f"over an L={front['L']:.2e}-site Brillouin-zone mesh in "
            f"{core_h(10016329)} core-h (< 100 core-h/run cap; 64 cores on one "
            "a128 node, ~1.1 h wall). Mean-field energy is size-frozen for "
            "L>~100 (converges as 1/L^2), so larger L only spends compute without "
            "changing the number: rel_err stays at the intrinsic mean-field bias "
            "of 18.24% vs the exact Lieb-Wu e0. Not UNSUITABLE — the mf card's "
            "scope explicitly covers 'unrestricted Hartree-Fock for lattice "
            "fermion models (Hubbard, t-J)'."),
    }
    (HERE / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    print(f"\nTOTAL core_h = {total_core_h}", file=sys.stderr)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4000)
