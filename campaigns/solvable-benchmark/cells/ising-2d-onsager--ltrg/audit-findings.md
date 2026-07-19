# AUDIT FINDINGS — ising-2d-onsager--ltrg (R13 redo, one allowed)

Orchestrator audit, 2026-07-20. Read after the brief; narrows, never replaces it.

## Accepted (preserve exactly)

- Route (single-layer LTRG on the exact symmetric row transfer network),
  software (ITensors.jl), the Dc ladder discipline with geometric
  row-extension remedies, all 11 runs, monitoring, and R12 cleanup. The
  Dc=2048 → 320 core·h projection is a valid geometry stop FOR THE Dc AXIS.

## Rejected: COMPLETED at an undiagnosed accuracy plateau (R3)

Your own record shows the Dc axis stopped being the accuracy knob at Dc=64,
and the ladder kept climbing the wrong axis to a frozen answer:

1. u rel_err: 0.0122 (Dc4) → 0.00577 (8) → 0.00178 (16) → 0.00027 (32)
   → 0.00191 (64) → 0.00197 frozen bit-identical through Dc=1024. Sixteen-fold
   Dc growth, zero movement — the card's "observable stops moving as Dc grows"
   signal (method-ltrg:138) fired, but AWAY from the oracle, while your
   discarded weights (1e-13) say truncation is not the dominant error. A
   frozen plateau 7× worse than your own Dc=32 point is an anomaly demanding
   diagnosis, not a terminal answer.
2. The u estimator is your own choice, not a card prescription: symmetric
   difference with delta_beta = 5e-4, cited to ORACLE.md:26 — a line that
   defines u analytically and says nothing about stencils. Worker-chosen
   knobs are yours to vary when the evidence indicts them (R3 remedies).
3. You compute free energy per site every run but never paired it as an
   oracle-checked observable (obs[] lacks it; the card's own observable list
   leads with it, method-ltrg:20). Your Dc=1024 f = -2.1096510129 vs exact
   -2.1096511446 → rel_err ≈ 6e-8 — 30,000× better than your u. Pairing f
   would have exposed immediately that the contraction is fine and the u
   extraction is what's broken.
4. Plausible mechanism to test (not a conclusion): at beta_c ± 5e-4 the
   correlation length ~ 1/delta_beta rivals your converged row counts
   (rows ≈ 965 at residual 9e-11), so the side points may pass the residual
   criterion before reaching the thermodynamic limit, leaving an asymmetric,
   Dc-frozen error that the difference quotient amplifies by 1/(2·delta_beta).

## Redo scope

1. Pair free_energy_per_site (and ln z per site) as oracle-checked obs at
   every retained rung — the card's primary observable.
2. Diagnose the u freeze with your own knobs, cheapest first:
   a. delta_beta sweep at fixed Dc (e.g. 5e-3, 5e-4, 5e-5) — if u moves
      materially, the stencil/window owns the error;
   b. row-extension at the side points beyond the residual stop (your own
      declared geometric remedy) — test whether rows, not Dc, froze u;
   c. optionally a two-h Richardson estimate once (a) and (b) identify the
      dominant term.
3. Re-emit u across the Dc ladder at the validated setting. If u now
   converges toward the oracle with Dc, the ladder continues per R3 until
   geometry (Dc=2048 projection stands) — likely COMPLETED at a real
   accuracy. If a validated estimator still leaves a Dc-frozen floor,
   record the diagnosis as the wall evidence — that is a genuine finding.
4. Budget: 2.42 of the 200 core·h fuse used; per-run cap 100 unchanged.
   Same R14 monitoring, R12 cleanup; reusing this cell's own env is fine.
