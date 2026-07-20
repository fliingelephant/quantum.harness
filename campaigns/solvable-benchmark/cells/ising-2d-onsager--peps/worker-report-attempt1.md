# ising-2d-onsager × PEPS worker report

Runtime state: `FAILED`. Fixed-tensor PEPSKit CTMRG represented H = −Σ⟨ij⟩sᵢsⱼ with J = 1 as an infinite 1×1 square-lattice partition-function network and climbed χ_env = 20, 40, 80.

At the largest complete curve χ_env = 40, the free energy at T = 2 has relative error 1.51523e-15 and |m| has relative error 1.09643e-15 against Onsager/Yang. The card-prescribed energy insertion gives u/N = -1.74145061125733 versus -1.74556457531255 (relative error 0.00235681). At T_c the residual is 3.18028e-05 after 2000 iterations.

The 2×2 tensor construction agreed with direct spin enumeration to a maximum relative error of 8.33424e-15. Every environment rung retained native CTMRG residuals and iteration counts; failed setup attempts and nonconverged points remain in `result.json` as raw evidence.

At χ_env = 80, T = 1.5, PEPSKit reached maxiter = 2000 with residual 1.09841e-07 > 1e-8 after 2152.83 s. This exhausts both card remedies (larger χ_env and larger maxiter), so the ladder terminates at an evidenced convergence hard wall after 12.9644 cumulative core·h; T = 2 had only begun when the remaining curve was halted.

Re-run a rung with `campaigns/solvable-benchmark/cells/ising-2d-onsager--peps/submit_rung.sh <chi_env> <partition> <HH:MM:SS> <cpus>`. Rebuild records with `python3 campaigns/solvable-benchmark/cells/ising-2d-onsager--peps/assemble_results.py`, then render the figure with `uv run --with matplotlib python campaigns/solvable-benchmark/cells/ising-2d-onsager--peps/plot_ladder.py`.
