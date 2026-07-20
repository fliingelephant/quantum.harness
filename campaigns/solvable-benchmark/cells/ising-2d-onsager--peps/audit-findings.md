# AUDIT FINDINGS — ising-2d-onsager--peps (R13 redo, one allowed)

Orchestrator audit, 2026-07-20. Read after the brief; narrows, never replaces it.

## Accepted (preserve exactly — do not delete or rewrite)

- Route (fixed-tensor single-layer CTMRG of the infinite partition function),
  software (PEPSKit.jl/TensorKit.jl), tensor construction validated against 2×2
  enumeration (8.3e-15), the χ=20/40 runs, all monitor evidence, and the
  machine-exact results: free energy rel_err ≤ 5e-15 and |m| rel_err ≤ 2.6e-11
  at T = 1.5, 2.0, 2.2 (χ=40) vs Onsager/Yang. These stand as evidence the
  contraction is CORRECT.

## Rejected: FAILED attribution (R5)

Your record refutes its own verdict. FAILED requires a hard wall of the
METHOD with evidence. But:

1. The same converged environments give f and |m| at machine precision —
   the card's own canonical classical-Ising targets (method-peps:55-58).
   Only the energy insertion is wrong, by a T-dependent, sign-flipping
   0.2–10% (less negative than oracle at T≤2, more negative at T≥2.2).
   A χ-independent, structured discrepancy in one observable while the
   others are exact evidences a defective E insertion, not a method wall.
   The card warns exactly here: "Do not copy observable formulas across
   [environment types] blindly" (method-peps:89-91).
2. A zero-cost isolation check existed and was not run: thermodynamic
   consistency u = f − T ∂f/∂T (the identity the oracle card itself uses,
   ORACLE.md self-test anchor 4). Your f(T) is machine-exact — a locally
   refined T-grid around any target T gives u to ~1e-6+ by central
   differences, from data you already produce.
3. The χ=80, T=1.5 residual stall (1.1e-7 > 1e-8 at maxiter 2000) is a
   tolerance formality where physics already converged (f, m exact at
   χ=40); deep-ordered-phase CTMRG stalls are initialization-sensitive
   (your own cited symmetry-breaking convention line, method-peps:87-88).
   It does not evidence a method wall for the cell.

## Redo scope

1. Isolate the E insertion: validate it the same way you validated O —
   exact small-lattice enumeration of the NN correlator ⟨s_i s_j⟩ (2×2
   and/or 3×3) vs your insertion's output on the same finite network, plus
   the u = f − T ∂f/∂T cross-check against your machine-exact f on a
   locally refined grid. Diagnose whether the defect is in your tensor
   construction or in the library's E-tensor convention (e.g. per-bond vs
   per-site, one-site vs two-site insertion). Record whichever it is in
   choices/deviations with evidence.
2. With a validated insertion, re-emit u across the T grid at χ=40 (and
   χ=80 where feasible). If u then matches Onsager at the accuracy f
   suggests, the cell is COMPLETED — continue the χ ladder per your own
   plan (χ=160 next) until R2/R3 geometry or an evidenced wall.
3. If a correctly-validated insertion STILL leaves a χ-independent u
   discrepancy, FAILED stands — attach the isolation evidence; that would
   be a genuine, valuable finding.
4. For the T=1.5 χ=80 stall: apply an initialization remedy consistent
   with your recorded symmetry-breaking convention (method-peps:87-88), or
   record the tolerance-vs-observable-convergence distinction as evidence
   and move on; do not let a formality at an already-exact point terminate
   the ladder.
5. Budget: cell has used 12.96 of the 200 core·h fuse; per-run cap 100
   core·h unchanged. Same R14 monitoring, R12 cleanup, R15 env reuse of
   your own cell env is fine.
