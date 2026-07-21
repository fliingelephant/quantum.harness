#!/usr/bin/env python3
"""Scope gate for cell kicked-ising-floquet x vmc.

Verdict: UNSUITABLE (observable-inexpressibility).

This script does NOT run VMC. It documents, and re-derives from the live oracle,
why the FIXED method `vmc` cannot form a (value, oracle, rel_err) triple for the
one scored physics observable of the kicked-Ising Floquet card — the
disorder-averaged spectral form factor

    K(t) = < | tr U_F^t[h] |^2 >_h ,   U_F = e^{-iH_K} e^{-iH_I} ,   PBC,

at the self-dual point |J| = |b| = pi/4.  Run it to reproduce the reference
K(t) that a *suitable* method would have to match:

    cd .knowledge/solvable && uv run python \
        ../../campaigns/solvable-benchmark/cells/kicked-ising-floquet--vmc/scope_gate.py

------------------------------------------------------------------------------
Why the SFF is inexpressible by VMC (method-vmc), adversarially:

VMC's OUTPUT SPACE (skills/method-vmc, verbatim):
  - references/vmc-methodology.md:17-20 — the variational principle:
      E(theta) = <psi_theta|H|psi_theta> / <psi_theta|psi_theta>  >=  E_0 ,
    an UPPER BOUND on the GROUND-STATE energy of a Hermitian H bounded below.
  - references/vmc-methodology.md:29-30 — "The whole method is *zero-temperature,
    ground-state* by default; finite-T and real-time variants exist (t-VMC,
    Section 4 note) but are out of scope here except where noted."
  => VMC produces a single-state Rayleigh-quotient energy and single-state
     expectations <psi_theta|O|psi_theta>.  Nothing else is in scope.

THE OBSERVABLE:
  K(t) = <|tr U_F^t|^2>_h  is (i) a TRACE over the full 2^L Hilbert space
  (an infinite-temperature / unweighted sum, tr U_F^t = sum_n e^{-i phi_n t}
  over ALL quasi-energies phi_n), (ii) of a UNITARY Floquet operator U_F that
  has NO ground state and no lower bound (eigenphases fill the circle), and
  (iii) a REAL-TIME (stroboscopic) object.  It is not a ground-state energy and
  not any single-state expectation value.  VMC's output space is DISJOINT from
  it — exactly the situation that made kicked-ising-floquet--mcrg UNSUITABLE.

The three conceivable escapes all fail (not on efficiency — structurally):
  1. Full spectrum via excited states: method-vmc has NO excited-state / spectrum
     / eigenphase route (grep: zero hits), and the variational principle (:17-20)
     needs a Hermitian H bounded below; U_F is unitary.  All 2^L eigenphases
     would need 2^L optimizations — exponential, not a route.
  2. t-VMC + typicality (tr U_F^t ~ d <r|U_F^t|r>):  real-time t-VMC is
     "out of scope here" (:29-30); it evolves ONE variational state and yields a
     single-state expectation, never a trace; and at the self-dual (dual-unitary,
     maximal-scrambling) point a seed scrambles to volume-law entanglement in a
     few periods — no poly-parameter NQS can hold it.
  3. Product-ansatz "factorized trace" (what MF did):  that is a mean-field
     DECOUPLING OF THE OPERATOR (method-mf card line 29), turning U_F into
     prod_j u_j so the trace factorizes.  VMC never approximates the operator;
     it approximates the ground STATE.  The move is unavailable to VMC.

Contrast within this row (calibration):
  - kicked-ising-floquet--mf  -> COMPLETED: its defining move (Weiss decoupling)
    makes tr U_F^t factorize into g(t)^L, a genuine K(t) number (very wrong;
    rel_err ~304 at t=3) — expressible, so ATTEMPT.
  - kicked-ising-floquet--mcrg -> UNSUITABLE: output {couplings, exponents}
    disjoint from K(t) — same ground as here.
  - ising-2d-onsager--vmc -> UNSUITABLE: SAME card:line (:29-30), finite-T out of
    scope — the direct VMC precedent.
------------------------------------------------------------------------------
"""
import importlib.util
from pathlib import Path

# Locate the solvable KB and the kicked-Ising oracle relative to this file.
HERE = Path(__file__).resolve()
REPO = HERE.parents[4]                      # .../<worktree>
ORACLE = REPO / ".knowledge" / "solvable" / "kicked-ising-floquet" / "oracle.py"


def _load_oracle():
    spec = importlib.util.spec_from_file_location("kif_oracle", ORACLE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reference(L=8, nreal=48, tmax=5, seed=7):
    """Reference the scored observable K(t); the value VMC would have to match."""
    o = _load_oracle()
    out = o.compute(L=L, nreal=nreal, tmax=tmax, seed=seed)
    print(f"# kicked-Ising Floquet, self-dual |J|=|b|=pi/4, L={L}, "
          f"nreal={nreal}, seed={seed}")
    print(f"twoway_UF_residual = {out['twoway_UF_residual']:.3e}  "
          "(code-correctness anchor, not a scored observable)")
    print("scored observable  K(t) = <|tr U_F^t|^2>_h   (BKP odd-t: 2t-1, t<=5)")
    for t in range(1, tmax + 1):
        print(f"  sff_selfdual_t{t} = {out[f'sff_selfdual_t{t}']:.6f}"
              f"   sff_control_t{t} = {out[f'sff_control_t{t}']:.6f}")
    return out


if __name__ == "__main__":
    print(__doc__)
    print("=" * 78)
    print("Oracle reference (the K(t) a suitable method must reproduce):\n")
    reference()
    print("\nVERDICT: UNSUITABLE — observable-inexpressibility. VMC output space "
          "(ground-state\nenergy / single-state expectation of a Hermitian H) is "
          "disjoint from a full-\nspectrum trace of a unitary Floquet operator. "
          "No VMC run was performed.")
