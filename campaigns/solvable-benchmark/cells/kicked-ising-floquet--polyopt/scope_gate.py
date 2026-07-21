#!/usr/bin/env python3
"""Scope gate for kicked-ising-floquet x polyopt.

Reproduces the UNSUITABLE ruling: the polyopt method (moment-SOS / NPA
hierarchy) cannot express this cell's scored observable, the disorder-averaged
spectral form factor. Runs the oracle to display exactly what is scored, then
states the observable-inexpressibility argument with the method-card quote.

Usage:
    python scope_gate.py            # print ruling + recorded oracle values
    python scope_gate.py --run      # also re-run the oracle live via `uv run`

Exit 0 in all cases (this is a decision artifact, not a benchmark run).
"""
import subprocess
import sys
from pathlib import Path

# ---- 1. What the oracle scores -------------------------------------------
# The ONLY scored physics observable is the disorder-averaged spectral form
# factor K(t) = <|tr U_F^t[h]|^2>_h  (ORACLE.md:13,15; oracle.py:114-140).
# U_F = e^{-iH_K} e^{-iH_I} is the UNITARY Floquet operator; tr U_F^t sums
# e^{i t theta_n} over ALL 2^L eigenphases -> a full-spectrum, real-time
# (integer Floquet time t), disorder-averaged trace. twoway_UF_residual is a
# code-correctness anchor (two U_F assemblies agree to 1e-12), not a physics
# observable to reproduce.
ORACLE_CMD = ["uv", "run", "python", "kicked-ising-floquet/oracle.py",
              "--L", "8", "--nreal", "48", "--tmax", "5", "--seed", "7"]

# Verified by this worker on 2026-07-21 (see run.log):
RECORDED = {
    "twoway_UF_residual": 3.834139181812232e-15,
    "sff_selfdual_t1_5": [0.7304170452747974, 1.8052064888073878,
                          4.269674511857976, 3.7385191813814598,
                          10.06444880162905],
    "sff_control_t1_5":  [6.296992531119901, 3.643277770436681,
                          8.37460992942065, 6.5375312059641395,
                          9.160860490353024],
    "exact_TL_benchmark": "K(t) -> 2t-1 (t odd, t<=5), 2t (t odd, t>=7)",
}

# ---- 2. Why polyopt cannot express K(t) ----------------------------------
# The moment-SOS / NPA hierarchy optimizes a POLYNOMIAL in noncommuting
# operators and returns a ONE-SIDED EXTREMAL bound. Its four problem types
# (method-polyopt SKILL.md:17,77-83) are all static/extremal:
PROBLEM_TYPES = {
    "operator optimization":  "lower bound on the MIN eigenvalue of a "
                              "polynomial Hamiltonian -- K(t) is a "
                              "full-spectrum trace, not an extremal eigenvalue",
    "Bell inequality":        "Tsirelson max of a Bell expression -- K(t) is "
                              "not a Bell expression",
    "state-polynomial":       "optimizes products of single-state expectations "
                              "<A><B>; tr U_F^t is a FULL trace (sum over all "
                              "eigenphases), U_F^t is a matrix exponential "
                              "(not a polynomial), and K(t) is a DEFINITE "
                              "value, not an extremum",
    "observable certification": "min/max <O> at a Hamiltonian GROUND STATE "
                              "under an energy window -- U_F is a Floquet "
                              "unitary with no ground state; tr U_F^t is not "
                              "a ground-state polynomial expectation",
}

# Exact method-card exclusion (verbatim, file:line):
CARD_REF = "skills/method-polyopt/SKILL.md:70"
CARD_QUOTE = ("| Full spectrum, dynamics | ED `/method-ed`, MPS "
              "`/method-mps` | the hierarchy targets the extremal eigenvalue; "
              "no dynamics formulation exists |")


def _repo_root():
    p = Path(__file__).resolve()
    for up in p.parents:
        if (up / ".knowledge" / "solvable").is_dir():
            return up
    return None


def main():
    print("=" * 74)
    print("kicked-ising-floquet x polyopt  ->  UNSUITABLE")
    print("primary ground: observable-inexpressibility (real-time / "
          "full-spectrum dynamics)")
    print("=" * 74)

    print("\n[1] Scored observable (oracle):")
    print("    K(t) = <|tr U_F^t[h]|^2>_h   disorder-averaged spectral form "
          "factor")
    print("    U_F = e^{-iH_K} e^{-iH_I} (UNITARY Floquet map); tr U_F^t = "
          "sum_n e^{i t theta_n}")
    print("    -> real-time (integer Floquet time t), full eigenphase "
          "spectrum, disorder-averaged.")
    print(f"    exact TL benchmark: {RECORDED['exact_TL_benchmark']}")

    if "--run" in sys.argv:
        root = _repo_root()
        if root is not None:
            print("\n[1a] Live oracle re-run:")
            r = subprocess.run(ORACLE_CMD, cwd=root / ".knowledge" / "solvable",
                               capture_output=True, text=True)
            sys.stdout.write(r.stdout)
            if r.returncode != 0:
                sys.stderr.write(r.stderr)
        else:
            print("\n[1a] (repo root not found; showing recorded values)")
    print("\n    recorded (verified 2026-07-21):")
    print(f"      twoway_UF_residual = {RECORDED['twoway_UF_residual']:.3e} "
          "(code anchor, not a physics observable)")
    print(f"      sff_selfdual t=1..5 = {RECORDED['sff_selfdual_t1_5']}")
    print(f"      sff_control  t=1..5 = {RECORDED['sff_control_t1_5']}")

    print("\n[2] polyopt problem types (SKILL.md:17,77-83) vs K(t):")
    for name, why in PROBLEM_TYPES.items():
        print(f"    - {name}: {why}. [X]")
    print("    Root cause: the hierarchy bounds EXTREMA of POLYNOMIALS; K(t) "
          "is a DEFINITE,")
    print("    full-spectrum, real-time trace of a matrix-exponential unitary.")

    print(f"\n[3] Verbatim method-card exclusion ({CARD_REF}):")
    print(f"    {CARD_QUOTE}")
    print("    -> a statement of mathematical non-existence, NOT efficiency or "
          "routing advice.")

    print("\n[4] Verdict: UNSUITABLE. Zero runs, zero core-hours, no Slurm "
          "submissions.")
    print("    Precedents: ising-2d-onsager--polyopt (UNSUITABLE, same "
          "'Route elsewhere' table,")
    print("    SKILL.md:71-73); kicked-ising-floquet--mcrg (UNSUITABLE, same "
          "SFF observable-inexpressibility).")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
