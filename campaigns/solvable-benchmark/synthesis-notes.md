# Synthesis notes (orchestrator memos for verdict.py / MATRIX.md / report)

Standing rulings and re-scoring instructions accumulated during audits.
verdict.py and the report must consume these; they are not amendments to
worker records (R6).

1. **Finite-L re-scoring for critical-point stochastic/variational cells.**
   ising-2d-onsager--qmc (L=256 at Tc) and ising-2d-onsager--qcs (L=3/4 at
   Tc) pair obs[] against thermodynamic-limit oracles; their residuals are
   dominated by physical 1/L finite-size shifts. Re-score against
   finite-torus references derived from the oracle's Kaufman ln Z
   (β-derivative for u). qcs L=3 already evidences 5.5e-6 agreement vs
   finite torus in its report.
2. **onsager-qcs status ruling (R5).** Worker-labeled FAILED is a legal
   budget-geometry termination: score as COMPLETED with largest accepted
   rung L=3. See deviations.jsonl entry.
3. **hubbard-1d-lieb-wu--ed coverage caveat.** U(1)-only Lanczos reached
   L=18 (75.4 core·h). Translation resolution (unused, recorded per card)
   shrinks the L=20 block to ~1.7e9 per k-sector — projected ~60-90 core·h
   and memory-feasible, vs memory-infeasible unresolved. Matrix entry
   should read: "L=18 achieved; k-resolved L=20 projected feasible,
   untested." One R13 redo already spent; ceiling partly set by the audit's
   own redo scoping.
4. **Tensor-network derivative-observable defect class.** peps (E-insertion
   factor, card example provably wrong by 0.199) and ltrg (side-point row
   truncation at a pre-asymptotic residual plateau) both nailed Z-level
   quantities while fumbling u until redos isolated the extraction. Card
   fix chip: task_d79991b5 (pepskit). Report should surface the pattern.
5. **FTLM degeneracy wall on classical spectra.** onsager-ed: FTLM's
   Ritz-sum estimator returns bit-identical wrong estimates on massively
   degenerate diagonal spectra (M_L 50→100 evidence); TPQ immune. A
   genuine method×model capability fact for the matrix.
