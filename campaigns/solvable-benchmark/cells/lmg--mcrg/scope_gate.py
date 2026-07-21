#!/usr/bin/env python3
"""lmg × mcrg scope gate — reproduces the UNSUITABLE ruling and the oracle reference.

Run from the cell directory:
    cd campaigns/solvable-benchmark/cells/lmg--mcrg && python scope_gate.py

The gate fires BEFORE any route/tool/software selection or compute: MCRG's output
space is disjoint from the LMG benchmark observable (ground-state energy per spin),
and the LMG Hamiltonian has no lattice for MCRG's real-space block-spin RG to act on.
No Slurm job, no remote env, 0 core·h — consistent with aklt-chain--mcrg,
hubbard-1d-lieb-wu--mcrg (same method, UNSUITABLE) and lmg--peps (same model,
UNSUITABLE by the identical no-lattice domain exclusion).
"""
import subprocess
from pathlib import Path

# Repo root = five parents up from this file (cells/<cell>/scope_gate.py).
REPO = Path(__file__).resolve().parents[4]
SOLVABLE = REPO / ".knowledge" / "solvable"

# The MCRG method card, quoted verbatim below with 1-based line numbers.
CARD = REPO / "skills" / "method-mcrg" / "SKILL.md"
ORACLE_MD = SOLVABLE / "lmg" / "ORACLE.md"


def oracle_reference():
    """Run the provided LMG oracle (its own uv env) and parse the reference values."""
    out = subprocess.run(
        ["uv", "run", "python", "lmg/oracle.py", "--N", "100", "--h", "0.5"],
        cwd=SOLVABLE, capture_output=True, text=True, check=True,
    ).stdout
    ref = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = (s.strip() for s in line.split("=", 1))
            ref[k] = v
    return ref


# ── Ground 1: observable inexpressibility ────────────────────────────────────
#   LMG benchmark observable = ground-state energy per spin (ORACLE.md:37-38,
#   e0_thermodynamic = -0.3125 at h=0.5,J=1 — exactly what lmg--ed reproduced),
#   plus the order parameter <S_x>/N (ORACLE.md:40) and the gap. MCRG never
#   forms a ground-state energy, order parameter, or gap.
OBSERVABLE_QUOTE = (  # skills/method-mcrg/SKILL.md:68
    "MCRG fits only when the target is critical-point data (exponents or "
    "renormalized couplings), or a quantum model mapped to classical."
)
OBSERVABLE_REINFORCE = {
    "skills/method-mcrg/SKILL.md:13": "Target. The renormalized couplings K', and the critical exponents",
    "skills/method-mcrg/SKILL.md:44": "renormalized coupling constants of lattice models at/near a critical fixed point",
    "skills/method-mcrg/SKILL.md:10": "MCRG computes the critical behavior of a classical spin model",
}

# ── Ground 2: domain exclusion (no lattice for real-space block-spin RG) ──────
#   LMG H = -(J/N)S_x^2 - h S_z is all-to-all / infinite-range collective spin
#   (ORACLE.md:7,9,13): complete graph K_N, permutation-symmetric, zero spatial
#   dimension. MCRG's block map (group 3x3 spatial neighbours by majority vote)
#   and its RG-Jacobian exponents (lambda = b^y, b = spatial rescaling) are
#   undefined without a lattice. The "quantum mapped to classical" clause does
#   not rescue it: LMG Trotterizes to a (0+1)-D fully-connected classical model,
#   still not a d>=1 real-space lattice to block.
DOMAIN_QUOTE = (  # skills/method-mcrg/SKILL.md:3 (description)
    "real-space block-spin RG on lattice spin models"
)
DOMAIN_REINFORCE = {
    "skills/method-mcrg/SKILL.md:10": "coarsening the lattice and tracking how the model's interactions change",
    "skills/method-mcrg/SKILL.md:12": "Group the spins into blocks (e.g. 3x3), replace each block by one coarse spin via a fixed rule (usually majority vote)",
    "skills/method-mcrg/SKILL.md:44": "renormalized coupling constants of lattice models at/near a critical fixed point",
}


def main():
    ref = oracle_reference()
    print("=" * 78)
    print("lmg × mcrg — SCOPE GATE → UNSUITABLE (0 core·h, no compute)")
    print("=" * 78)
    print("\nOracle reference (values an MCRG route would have to reproduce):")
    for k, v in ref.items():
        print(f"    {k:20s} = {v}")
    print(f"\n  benchmark observable  = ground-state energy per spin"
          f"  (ORACLE.md:37-38, e0_thermodynamic = -0.3125; reproduced by lmg--ed)")

    print("\nGround 1 — observable inexpressibility")
    print(f"  {CARD.relative_to(REPO)}:68")
    print(f'    "{OBSERVABLE_QUOTE}"')
    print("  MCRG output space = {renormalized couplings K', critical exponents};")
    print("  it never forms a GS energy / order parameter / gap. Sets are disjoint")
    print("  → no (value, oracle, rel_err) triple exists.")
    for ref_line, q in OBSERVABLE_REINFORCE.items():
        print(f'    reinforced {ref_line}: "{q}"')

    print("\nGround 2 — domain exclusion (no lattice for real-space block-spin RG)")
    print(f"  {CARD.relative_to(REPO)}:3")
    print(f'    "{DOMAIN_QUOTE}"')
    print("  LMG is all-to-all / infinite-range collective spin (complete graph K_N,")
    print("  permutation-symmetric, no spatial dimension) — no block map τ, no")
    print("  rescaling factor b, no coupling flow. The quantum→classical clause does")
    print("  not rescue it (LMG Trotterizes to (0+1)-D fully-connected, not a lattice).")
    for ref_line, q in DOMAIN_REINFORCE.items():
        print(f'    reinforced {ref_line}: "{q}"')

    print("\nNeither ground is efficiency or routing advice (brief.md:11-13).")
    print("Precedent: aklt-chain--mcrg, hubbard-1d-lieb-wu--mcrg (same method,")
    print("UNSUITABLE); lmg--peps (same model, UNSUITABLE by the same no-lattice")
    print("domain exclusion). Home-domain COMPLETED fit = ising-2d-onsager--mcrg")
    print("(classical model AT its critical point, oracle = critical-point data).")
    print("\nVERDICT: UNSUITABLE. Gate fired before software/env/Slurm. 0 core·h.")


if __name__ == "__main__":
    main()
