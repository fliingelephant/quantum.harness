# ising-2d-onsager × PEPS worker report

Runtime state: `COMPLETED`. Fixed-tensor PEPSKit CTMRG represented H = −Σ⟨ij⟩sᵢsⱼ with J = 1 as an infinite 1×1 square-lattice partition-function network and completed the corrected χ_env = 20, 40, 80, 160 ladder.

At χ_env = 160, T = 2, u = -1.74556457531256 versus Onsager -1.74556457531255 (relative error 1.52646e-15); f − T∂Tf independently gives -1.74556431717894 (relative error 1.4788e-07). Free-energy and |m| relative errors are 4.32923e-16 and 6.09129e-16.

The rejected documented E factor misses direct 2×2/3×3 enumeration by up to 0.19878; the corrected basis-aware insertion agrees to 9.39937e-12. The largest per-grid 2×2 insertion error is 9.32587e-15.

Residual-capped points (9 at χ_env = 160) are retained separately from observable convergence, as required by the audit. The next χ_env = 320 rung projects to 144.249 core·h, above the 100 core·h run cap; the cell stops legally after 52.7233 cumulative core·h.

Re-run a corrected rung with `campaigns/solvable-benchmark/cells/ising-2d-onsager--peps/submit_rung.sh <chi_env> <partition> <HH:MM:SS> <cpus>`. Rebuild records with `python3 campaigns/solvable-benchmark/cells/ising-2d-onsager--peps/assemble_results.py`, then render the figure with `uv run --with matplotlib python campaigns/solvable-benchmark/cells/ising-2d-onsager--peps/plot_ladder.py`.
