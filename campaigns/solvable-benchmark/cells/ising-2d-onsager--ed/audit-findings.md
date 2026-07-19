# AUDIT FINDINGS — ising-2d-onsager--ed (R13 redo, one allowed)

Orchestrator audit, 2026-07-20. This file is appended to your brief. Read it
after the brief; it narrows, never replaces, the brief's rules.

## Accepted (do NOT redo, do NOT delete)

- Dense full-ED rungs L=2,3,4 (jobs 10006755, 10006757, 10006761) are ACCEPTED:
  route citation method-ed:73 valid while D permits; logZ_finite matches the
  Kaufman oracle at rel_err 0.0 every rung; sacct cross-checked; monitoring and
  cleanup verified. Keep every existing `runs[]` entry, artifact, and the R7
  smoke-retry deviation exactly as they are. Append to them; never rewrite.
- The classical→Sz mapping (s_i = 2S_i^z) and all conventions are ratified.

## Rejected: terminal claim at L=4

Your L=5 dense-memory wall (432.7 TB vs 500 GB) is REAL — for the dense
branch. It does not terminate the METHOD's ladder, because the card routes
your exact need past it:

- method-ed:73 (dense row, consequence column): "feasible only while D
  permits; beyond that, reformulate (energy window, stochastic trace) or
  shrink the system" — the card's own remedy list.
- method-ed:77: "no eigenpairs — T > 0 curves beyond full-spectrum sizes —
  FTLM / TPQ — stochastic trace over R random vectors; error shrinks with R
  and with D".
- method-ed:43: "Finite temperature — exact canonical sums at full-spectrum
  sizes; FTLM/TPQ pushes 10–15 sites further."

Your observable (finite-torus ln Z and u at T=2) at L≥5 is exactly "T>0
beyond full-spectrum sizes". R3 forbids stopping before the card's own
remedies are applied. Precedent: tfim-chain--mcrg redo (GPU wall did not
excuse skipping the card-legal CPU route).

## Redo scope (continue the ladder, FTLM/TPQ branch)

1. Select the FTLM/TPQ route per the card (zoo card `.knowledge/methods/ftlm-tpq`;
   the ed card names QuSpin's FTLM reference implementation, method-ed:93 —
   software selection is yours per the card's rules; record in choices.json).
2. Smoke: FTLM/TPQ at L=3 or 4 against your own exact dense ln Z and u
   (machine-checkable cross-validation of the estimator + its σ).
3. Production: L=5 (2^25 basis — vector fits trivially). Record obs with
   value/oracle/rel_err AND sigma (stochastic method, schema requires it).
   Push R (random vectors) / Lanczos depth within card guidance and budget.
4. Next rung L=6: evidence its wall with your own arithmetic (2^36 × 8 B
   ≈ 550 GB per Lanczos vector vs 500 GB i64m512u node — or a sector-resolved
   variant if you find one card-legal) or, if you find it feasible, run it.
   Stop only on evidenced wall or >100 core·h projection from measured rates.
5. Update result.json (append runs; status_runtime reflects the FULL ladder),
   worker-report.md, ladder plot. Same monitoring (R14), cleanup (R12),
   deviations discipline. Budget note: cell has used 1.04 of the 200 core·h
   fuse; per-run cap 100 core·h unchanged.
