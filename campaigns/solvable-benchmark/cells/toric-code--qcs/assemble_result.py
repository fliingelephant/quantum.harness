"""Assemble result.json from fetched per-L manifests (results/run-L*.json) + a
jobinfo sidecar mapping size -> (slurm_job, cores, elapsed_s). core_h = cores *
elapsed_s/3600 (from sacct Elapsed, the true wall, not compute time)."""
import glob
import json
import sys
from pathlib import Path

CELL = Path(__file__).resolve().parent
jobinfo = json.loads((CELL / "jobinfo.json").read_text()) if (CELL / "jobinfo.json").exists() else {}

runs = []
for f in sorted(glob.glob(str(CELL / "results" / "run-L*.json")), key=lambda p: int(p.split("run-L")[1].split(".")[0])):
    d = json.loads(Path(f).read_text())
    L = d["L"]
    ji = jobinfo.get(str(L), {})
    cores = ji.get("cores")
    elapsed = ji.get("elapsed_s")
    core_h = round(cores * elapsed / 3600, 3) if (cores and elapsed) else None
    runs.append({
        "size": L,
        "n_qubits": d["n"],
        "observable": "e0_per_qubit",
        "value": d["e0_per_qubit"],
        "oracle": -1.0,
        "rel_err": d["rel_err"],
        "min_stabilizer_expectation": min(d["min_Av"], d["min_Bp"]),
        "slurm_job": ji.get("slurm_job"),
        "partition": ji.get("partition", "i96m3tu"),
        "cores": cores,
        "wall_s": elapsed,
        "core_h": core_h,
        "t_apply_s": round(d["t_apply"], 1),
        "t_meas_s": round(d["t_meas"], 1),
        "peak_rss_gb": round(d["peak_rss_gb"], 1),
        "source": ji.get("source", "this-round"),
    })

total_core_h = round(sum(r["core_h"] for r in runs if r["core_h"]), 2)
out = {
    "cell": "toric-code--qcs",
    "worker_model": "claude-fable-5",
    "method_route": ("QCS via TensorCircuit-NG stim-backed StabilizerCircuit (Clifford "
                     "representation). Toric-code ground state = stabilizer state prepared by "
                     "an exact Clifford circuit (spanning-tree CSS prep: H on tree edges + "
                     "CNOTs along tree paths); e0_per_qubit measured by conjugating each "
                     "weight-4 stabilizer through the inverse tableau (O(L^4) exact)."),
    "software": "TensorCircuit-NG 1.8.0 / stim 1.16.0 / JAX 0.10.2 (CPU), numpy 2.4.6",
    "status": "COMPLETED",
    "observable_note": ("e0_per_qubit; analytic oracle = -1 exactly (frustration-free commuting "
                        "stabilizers, E0=-N_s=-2L^2). gsd/gap_pair are not single Pauli "
                        "expectation values (cf. toric-code--qmc UNSUITABLE); energy is the "
                        "QCS-expressible observable, same as toric-code--mps."),
    "runs": runs,
    "core_hours_total": total_core_h,
    "largest_size": max(r["size"] for r in runs) if runs else None,
    "largest_n_qubits": max(r["n_qubits"] for r in runs) if runs else None,
    "stop_reason": sys.argv[1] if len(sys.argv) > 1 else "TODO",
}
(CELL / "result.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=2))
