#!/usr/bin/env python3
"""lmg--ltrg scope gate: reproduces the UNSUITABLE ruling + the oracle reference.

Verdict: UNSUITABLE by DOMAIN exclusion (model is all-to-all / infinite-range; it
is not a nearest-neighbour lattice model, so LTRG's elementary object cannot be
built).  Zero compute, zero Slurm, no deviation.

Run:  cd .knowledge/solvable && uv run python \
        ../../campaigns/solvable-benchmark/cells/lmg--ltrg/scope_gate.py
(or from the oracle dir with lmg/ importable — it only needs numpy+scipy, which the
 oracle's uv env already provides).

Why UNSUITABLE (the structural barrier, quoted verbatim from the fixed method card):

  LMG Hamiltonian:  H = -(J/N) S_x^2 - h S_z,   S_a = (1/2) sum_i sigma^a_i.
  S_x^2 = (1/4) sum_{i,j} sigma_i^x sigma_j^x  couples EVERY pair of spins (complete
  graph K_N, 1/N Kac scaling).  There is no spatial lattice, no dimension d, and no
  nearest-neighbour bond term h_{i,i+1}.

  LTRG is DEFINED only for local lattice models:
   - skills/method-ltrg/SKILL.md:8   "map a `d`-dimensional quantum lattice model to a
       `(d+1)`-dimensional classical tensor network by Trotter-Suzuki decomposition"
   - skills/method-ltrg/SKILL.md:20  "low-dimensional quantum lattice models - 1D /
       quasi-1D chains and 2D lattices (e.g. honeycomb)"
   - skills/method-ltrg/SKILL.md:120 "Split the LOCAL quantum Hamiltonian into
       Trotter-Suzuki pieces"
  and its ELEMENTARY OBJECT does not exist for LMG:
   - references/ltrg-methodology.md:58-59 "Take a 1D Hamiltonian of nearest-neighbour
       terms, H = sum_i h_{i,i+1}"
   - references/ltrg-methodology.md:60    "Split into an even and an odd bond group,
       H = H1 + H2, where all terms within H1 commute and all within H2 commute"
   - references/ltrg-methodology.md:75-80 "the elementary object is the TWO-SITE GATE /
       transfer tensor ... v = <s1 s4| exp(-tau h_{i,i+1}) |s2 s3>"

  LMG has no h_{i,i+1} (all-to-all, not nearest-neighbour) and K_N admits no even/odd
  commuting bond two-colouring for N>=3, so exp(-tau h_{i,i+1}) - LTRG's ONE elementary
  tensor - cannot be formed and no (d+1) local transfer network exists to contract.
  This is a MODEL-DOMAIN barrier (structural, not runtime cost), so it is NOT the
  "efficiency / routing advice -> attempt anyway" case.

  Note (preempting the auditor): the OBSERVABLE is not the problem.  e0 IS a legal LTRG
  target via beta->large (SKILL.md:139; the sibling aklt-chain--ltrg reached e0 to
  rel_err ~1e-8 that way).  What is excluded is the MODEL: LTRG needs a nearest-neighbour
  lattice Hamiltonian, LMG is all-to-all.  Direct thermal ED of the collective j=N/2
  block (the oracle's own trick) would give e0, but that is the lmg--ed method, not LTRG
  - method substitution, not an LTRG route.

  Precedent: lmg--peps is UNSUITABLE for the identical reason (PEPS and LTRG are sibling
  LOCAL-tensor-network methods; LMG has no lattice).  Every COMPLETED *--ltrg cell
  (aklt-chain, tfim-chain, hubbard-1d, toric-code, ising-2d) is a genuine local lattice.
"""
import sys
from pathlib import Path

# The oracle package lives at .knowledge/solvable/lmg/ ; make it importable no matter
# where this script is launched from.
HERE = Path(__file__).resolve()
SOLVABLE = HERE.parents[4] / ".knowledge" / "solvable"   # worktree/.knowledge/solvable
sys.path.insert(0, str(SOLVABLE))

from lmg import oracle  # noqa: E402


def main():
    print("=" * 72)
    print("lmg--ltrg SCOPE GATE  ->  VERDICT: UNSUITABLE (domain exclusion)")
    print("=" * 72)
    print("Model : H = -(J/N) S_x^2 - h S_z  (collective spin; all-to-all / K_N).")
    print("Method: LTRG needs nearest-neighbour h_{i,i+1} -> two-site gate")
    print("        exp(-tau h_{i,i+1}); LMG has none, so the elementary transfer")
    print("        tensor cannot be built and no (d+1) local network exists.")
    print("-" * 72)

    # Reference values LTRG would have had to reproduce (documented, not attempted).
    ref = oracle.compute(N=100, h=0.5, J=1.0)
    print("Oracle reference (N=100, h=0.5, J=1) -- what an LTRG run would target:")
    for k, v in ref.items():
        print(f"  {k:20s} = {v}")
    print(f"  e0_thermodynamic(N->inf) = {oracle.e0_thermo(1.0, 0.5)}  (= -5/16)")
    print("-" * 72)
    print("No card-legal BASELINE-LTRG construction exists for an all-to-all model:")
    print("  * no nearest-neighbour bond term h_{i,i+1}          (methodology.md:58-59)")
    print("  * K_N has no even/odd commuting bond split for N>=3  (methodology.md:60)")
    print("  * hence no two-site gate exp(-tau h_{i,i+1})         (methodology.md:75-80)")
    print("Zero compute, zero Slurm, no deviation.  STATUS = UNSUITABLE.")
    print("=" * 72)


if __name__ == "__main__":
    main()
