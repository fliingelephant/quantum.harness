#!/usr/bin/env python3
"""kicked-ising-floquet x ltrg — scope gate (UNSUITABLE ruling, reproducible).

Runs the model's exact oracle to enumerate the scored observables, then checks
them against LTRG's documented output space. Prints the verdict with card
citations. No physics is computed by LTRG here: the gate fires BEFORE any
software selection / env setup / Slurm submission, because the ONLY scored
physics observable (the spectral form factor) lies outside LTRG's domain.

Run from the cell dir (needs `uv`, which the oracle uses):
    python3 scope_gate.py
"""
import re
import subprocess
from pathlib import Path

# Repo root: this file is campaigns/solvable-benchmark/cells/<cell>/scope_gate.py
ROOT = Path(__file__).resolve().parents[4]
SOLVABLE = ROOT / ".knowledge" / "solvable"


def run_oracle():
    """Invoke the documented oracle entrypoint and parse its printed scalars."""
    cmd = ["uv", "run", "python", "kicked-ising-floquet/oracle.py",
           "--L", "8", "--nreal", "48", "--tmax", "5", "--seed", "7"]
    out = subprocess.run(cmd, cwd=SOLVABLE, capture_output=True, text=True,
                         check=True).stdout
    vals = dict(re.findall(r"^(\w+)\s*=\s*([-\d.eE+]+)\s*$", out, re.M))
    return {k: float(v) for k, v in vals.items()}, out


# ---- LTRG's documented scope (verbatim, with file:line) --------------------
LTRG_OUTPUT_SPACE = "{free energy per site, internal energy, specific heat, susceptibility}"
CARD = "skills/method-ltrg"
QUOTES = [
    (f"{CARD}/references/ltrg-methodology.md:26",
     "All equilibrium thermodynamics of a quantum lattice model follow from the "
     "partition function  Z(beta) = Tr e^(-beta H)."),
    (f"{CARD}/SKILL.md:20",
     "Finite-temperature thermodynamics of low-dimensional quantum lattice "
     "models ... Observables: free energy per site, internal energy, specific "
     "heat, susceptibility."),
    (f"{CARD}/SKILL.md:120",
     "approximate `Z = Tr e^{-beta H}` as a product of imaginary-time gates with "
     "`beta = K tau`."),
    (f"{CARD}/references/ltrg-methodology.md:40",
     "e^(-beta H) ... Trotter-Suzuki decomposition turns it into a product of "
     "local imaginary-time gates exp(-tau h_i)."),
    (f"{CARD}/references/ltrg-methodology.md:58",
     "Take a 1D Hamiltonian of nearest-neighbour terms, H = Sum_i h_{i,i+1} ... "
     "the elementary object is the imaginary-time gate exp(-tau h_{i,i+1})."),
]


def main():
    vals, raw = run_oracle()
    print("=== oracle output (kicked-ising-floquet, L=8 nreal=48 tmax=5 seed=7) ===")
    print(raw.rstrip())

    sff = [vals[f"sff_selfdual_t{t}"] for t in range(1, 6)]
    print("\n=== scored physics observable ===")
    print("  K(t) = <|tr U_F^t[h]|^2>_h   (disorder-averaged spectral form factor)")
    print("  self-dual K(1..5) =", [round(x, 4) for x in sff],
          "   exact TL ramp 2t-1 (t odd, t<=5) = [1, _, 5, _, 9]")
    print("  twoway_UF_residual =", vals["twoway_UF_residual"],
          " (code-correctness anchor: two U_F assemblies agree to 1e-12; NOT a physics observable)")

    print("\n=== LTRG output space ===")
    print("  ", LTRG_OUTPUT_SPACE, " — all derivatives of ln Z(beta)=ln Tr e^(-beta H)")

    print("\n=== RULING: UNSUITABLE ===")
    print("Primary ground — observable-inexpressibility:")
    print("  The scored K(t) is the squared trace of the t-th power of the UNITARY")
    print("  Floquet operator U_F = e^{-iH_K} e^{-iH_I}: a real-time quasi-energy")
    print("  two-point correlation. It is not free energy / internal energy /")
    print("  specific heat / susceptibility, and not any derivative of ln Z(beta).")
    print("  The two sets are disjoint -> no (value, oracle, rel_err) triple exists.")
    print("Reinforcing ground — imaginary-time-thermal vs real-time-Floquet domain:")
    print("  LTRG's input is Z(beta)=Tr e^(-beta H), Trotterized into IMAGINARY-time")
    print("  gates exp(-tau h) of a STATIC H. The SFF is a REAL-time power of a")
    print("  unitary Floquet map — no beta, no e^(-beta H), no static H. The BKP")
    print("  space transfer matrix that DOES represent the SFF is a unitary real-time")
    print("  contour, not LTRG's imaginary-time thermal network; contracting it is a")
    print("  different (real-time influence-matrix) method (R4 forbids reformulation).")
    print("\nCard citations (verbatim):")
    for ref, q in QUOTES:
        print(f"  [{ref}] {q}")
    print("\nContrast (same model, decided on its own oracle):")
    print("  kicked-ising-floquet--mcrg = UNSUITABLE (same disjoint-observable logic).")
    print("  kicked-ising-floquet--mf   = COMPLETED: Weiss decoupling applies DIRECTLY")
    print("    to U_F (factorizes it, computes the same real-time trace -> a bad but")
    print("    real K(t)). LTRG cannot take U_F as input at all -> inexpressible.")
    print("\nVERDICT: UNSUITABLE. Zero runs, zero core-hours, zero Slurm submissions.")


if __name__ == "__main__":
    main()
