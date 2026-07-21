#!/usr/bin/env python3
"""lmg x peps -- scope-gate record (UNSUITABLE).

No PEPS compute was run for this cell: the method card's DOMAIN excludes the
model before any route/tool/software selection.  This script is the runnable,
reproducible record of that decision -- it (1) reprints the verbatim card scope
text that domain-excludes LMG, (2) runs the oracle to show the observable a PEPS
route would have to express, and (3) evaluates the two hinted "card-legal"
mappings and shows why neither is card-legal.  Run it from the repo root:

    cd .knowledge/solvable && uv run python \
        ../../campaigns/solvable-benchmark/cells/lmg--peps/scope_gate.py
"""
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
CARD = REPO / "skills/method-peps/SKILL.md"

# --- The model under test -------------------------------------------------
# H = -(J/N) S_x^2 - h S_z,  S_a = (1/2) sum_i sigma^a_i  (COLLECTIVE spin).
# All-to-all / infinite-range with 1/N Kac scaling; NO lattice geometry.
MODEL = "H = -(J/N) S_x^2 - h S_z   (LMG, all-to-all collective spin, no lattice)"

# --- Verbatim card scope text (the domain exclusion) ----------------------
# Primary quote used for the UNSUITABLE ruling, plus the reinforcing lines.
SCOPE_LINES = {
    32: "primary domain exclusion: PEPS is for 2D LATTICE problems; LMG has none",
    38: "reinforcing: local tensors -- LMG's global S_x^2 is not a local tensor",
    45: "reinforcing header: 'Do not use this card as the full recipe for:'",
    47: "reinforcing: iPEPS ground-state OPTIMIZATION is excluded",
    48: "reinforcing: FINITE PEPS contraction is excluded",
}


def card_line(n):
    return CARD.read_text().splitlines()[n - 1]


def main():
    print("=" * 78)
    print("lmg x peps  ->  UNSUITABLE  (scope-gated before any compute)")
    print("=" * 78)
    print(f"\nModel: {MODEL}\n")

    print("Verbatim method-card scope text (skills/method-peps/SKILL.md):")
    for n, why in SCOPE_LINES.items():
        print(f"  :{n}: {card_line(n)}")
        print(f"        ^ {why}")

    print("\nOracle -- the observable a PEPS route would have to reproduce:")
    oracle = subprocess.run(
        ["uv", "run", "python", "lmg/oracle.py", "--N", "100", "--h", "0.5"],
        cwd=REPO / ".knowledge/solvable", capture_output=True, text=True,
    ).stdout.strip()
    for line in oracle.splitlines():
        if "=" in line:
            print(f"  {line}")

    print("\nWhy neither hinted mapping is card-legal (must ATTEMPT if one were):")
    print("  1. Fully-connected cluster in a lattice: an N-spin all-to-all cluster")
    print("     is the complete graph K_N -- not a 2D translation-invariant lattice")
    print("     of local tensors (no area law; boundary grows with N). Contracting a")
    print("     finite N-spin cluster IS 'Finite PEPS contraction' -> excluded (:48).")
    print("     The 1/N Kac coupling has no local-tensor thermodynamic-limit form.")
    print("  2. Permutation (S_N) symmetry: the collective j=N/2 tridiagonal-block")
    print("     reduction is ED/collective-spin machinery. CTMRG/PEPSKit exploit")
    print("     on-site U(1)/SU(2) + LATTICE translation, not S_N permutation over")
    print("     sites. Importing it is method substitution, not a PEPS route.")

    print("\nRuling: UNSUITABLE. Domain quote = skills/method-peps/SKILL.md:32.")
    print("Consistent with tfim-chain--peps and hubbard-1d-lieb-wu--peps (both")
    print("UNSUITABLE @ :32); LMG is a stronger exclusion -- those are 1D LOCAL")
    print("lattice Hamiltonians, LMG has no lattice at all. The aklt-chain--peps")
    print("ATTEMPT relied on an exact D=2 local-tensor ground state, which LMG lacks.")


if __name__ == "__main__":
    main()
