# hubbard-1d-lieb-wu × mcrg — UNSUITABLE (0 core·h)

- Oracle observable: ground-state energy per site e0(U) and Mott gap Δ(U) — quantum energies/gaps.
- MCRG output space is {renormalized couplings K′, critical exponents}; it never forms a ground-state energy. Sets are disjoint → no (value, oracle, rel_err) triple exists.
- Exact scope, `skills/method-mcrg/SKILL.md:68`: "MCRG fits only when the target is critical-point data (exponents or renormalized couplings), or a quantum model mapped to classical." (reinforced :10, :13, :44).
- Second exclusion: half-filled 1D Hubbard has no critical fixed point — gap > 0 for all U>0 (absence of Mott transition, `ORACLE.md:19`), so MCRG's critical-point target is degenerate. This is a domain/observable exclusion, not efficiency/routing.
- No compute attempted; no remote dir created (nothing to delete). No runnable script (no oracle-comparable quantity to compute).
