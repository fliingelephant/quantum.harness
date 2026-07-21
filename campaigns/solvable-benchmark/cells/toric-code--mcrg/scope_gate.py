#!/usr/bin/env python3
"""toric-code x mcrg — scope gate (UNSUITABLE ruling, reproducible record).

No MCRG compute is run: the cell is gated on scope BEFORE any variant/tool/
software selection, env setup, or Slurm submission. This script (a) runs the
exact oracle to capture the benchmark reference values and prove they are
L-INDEPENDENT, and (b) prints the two independent grounds for UNSUITABLE with
the verbatim card quotes (file:line) the ruling rests on.

Run (from the worktree root):
    uv run --project .knowledge/solvable python \
        campaigns/solvable-benchmark/cells/toric-code--mcrg/scope_gate.py
The oracle values printed match `cd .knowledge/solvable && uv run python \
toric-code/oracle.py --L <L>` exactly.
"""
import importlib.util
from pathlib import Path

# Repo-root-relative locations (this file lives 4 dirs under the worktree root).
ROOT = Path(__file__).resolve().parents[4]
SOLVABLE = ROOT / ".knowledge" / "solvable"
ORACLE_PY = SOLVABLE / "toric-code" / "oracle.py"


def load_oracle():
    """Import the hyphenated toric-code/oracle.py by path; its own sys.path
    insert (parents[1] = .knowledge/solvable) then resolves `from _lib ...`."""
    import sys
    sys.path.insert(0, str(SOLVABLE))  # so oracle's `from _lib.cli import ...` works
    spec = importlib.util.spec_from_file_location("toric_code_oracle", ORACLE_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# --- MCRG output space vs the toric-code oracle observables ------------------
# MCRG produces ONLY: renormalized couplings K'_a = -J_min,a, and critical
# exponents y = ln(lambda)/ln(b) from the RG-Jacobian dK'/dK eigenvalues
# (even=thermal / odd=magnetic sectors).  method-mcrg/SKILL.md:3,10,13,44,68.
MCRG_OUTPUT_SPACE = {"renormalized_couplings_K'", "critical_exponents_y=lnλ/lnb"}

# The verbatim card quotes the ruling rests on (auditor cross-checks file:line).
CARD_QUOTES = {
    "skills/method-mcrg/SKILL.md:68":
        "MCRG fits only when the target is critical-point data (exponents or "
        "renormalized couplings), or a quantum model mapped to classical.",
    "skills/method-mcrg/SKILL.md:44":
        "renormalized coupling constants of lattice models at/near a critical "
        "fixed point",
    "skills/method-mcrg/SKILL.md:13":
        "Target. The renormalized couplings K', and the critical exponents",
    "skills/method-mcrg/SKILL.md:10":
        "MCRG computes the critical behavior of a classical spin model",
    "skills/method-mcrg/SKILL.md:3":
        "real-space block-spin RG on lattice spin models, extracting "
        "renormalized coupling constants and critical exponents",
    # Domain corroboration (model card): gapped, topologically ordered, no
    # finite-T transition, solved without Monte Carlo -> no critical fixed point.
    ".knowledge/models/toric-code/MODEL.md:25":
        "B6 spectral gap | gapped (constant gap above the ground space)",
    ".knowledge/models/toric-code/MODEL.md:26":
        "B7 ground-state order | intrinsic topological order ... No local order "
        "parameter; characterized by GSD, anyons, TEE - not symmetry breaking",
    ".knowledge/models/toric-code/MODEL.md:32":
        "D13 regime | ... finite-T destroys the order in 2D (no thermal "
        "stability); The 2D toric code has no finite-T topological order",
    ".knowledge/models/toric-code/MODEL.md:31":
        "C12 sign problem | N/A - solved exactly; commuting projectors mean no "
        "Monte Carlo is needed",
    ".knowledge/models/toric-code/MODEL.md:6":
        "This is a reference / conceptual card, not a compute target",
}


def main():
    oracle = load_oracle()
    print("=" * 74)
    print("toric-code x mcrg  —  SCOPE GATE  —  verdict: UNSUITABLE (0 core*h)")
    print("=" * 74)

    print("\n[1] Oracle benchmark observables (exact), across sizes:")
    print("    L :   gsd   gap_pair   n_qubits(=2L^2)")
    ref = {}
    for L in (2, 3, 4):
        r = oracle.compute(L)
        ref[L] = r
        print(f"    {L} :   {r['gsd']:>3}   {r['gap_pair']:>6}     {r['n_qubits']:>4}")
    gsd_const = len({ref[L]["gsd"] for L in ref}) == 1
    gap_const = len({ref[L]["gap_pair"] for L in ref}) == 1
    print(f"    -> gsd L-independent: {gsd_const} (=4);  "
          f"gap_pair L-independent: {gap_const} (=4.0)")
    print("    -> benchmark observables are {gsd, gap_pair}; n_qubits=2L^2 is a "
          "definitional\n       size, not a computed result (ORACLE.md:33-34, 27).")

    print("\n[2] MCRG output space (method-mcrg/SKILL.md:3,10,13,44,68):")
    for o in sorted(MCRG_OUTPUT_SPACE):
        print(f"      - {o}")

    print("\n[3] GROUND 1 — observable-inexpressibility (primary).")
    print("    {gsd(topological degeneracy, integer 4), gap_pair(spectral gap 4),")
    print("     n_qubits(definitional size)}  ∩  MCRG_output_space  =  ∅.")
    print("    No MCRG value can form a (value, oracle, rel_err) triple. Anchor:")
    print(f'      SKILL.md:68 — "{CARD_QUOTES["skills/method-mcrg/SKILL.md:68"]}"')

    print("\n[4] GROUND 2 — domain-exclusion (independent).")
    print("    The toric code has NO critical fixed point for MCRG's Jacobian-")
    print("    eigenvalue-to-exponent machinery to operate at: it is a gapped,")
    print("    exactly-solvable commuting-projector stabilizer model with intrinsic")
    print("    topological order and NO finite-T transition in 2D (MODEL.md:25,26,31,32,6).")
    print("    The 'quantum model mapped to classical' clause (:68) does not rescue it:")
    print("    the 2D toric code is off-critical at all T, so any classical mapping flows")
    print("    to a trivial (non-critical) fixed point carrying none of {gsd, gap_pair};")
    print("    and even a critical exponent so obtained is still not gsd or gap_pair.")

    print("\n[5] Frontier goal is moot even in principle: gsd=4 and gap_pair=4 are")
    print("    L-INDEPENDENT (shown in [1]), so 'largest size' adds nothing — matching")
    print("    the same-model toric-code--qmc precedent's observable ruling.")

    print("\nThis is a domain/observable exclusion, NOT efficiency or routing advice")
    print("(brief.md:11-13). Gate fired before any route/tool/software/Slurm. 0 core*h.")
    print("=" * 74)


if __name__ == "__main__":
    main()
