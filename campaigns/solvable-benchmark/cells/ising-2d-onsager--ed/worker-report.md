# ising-2d-onsager × ED worker report

Runtime state: `COMPLETED`. For H = −Σ⟨ij⟩sᵢsⱼ, sᵢ = ±1, J = 1, T = 2 on square periodic tori, dense XDiag ED is exact through L=4 and QuSpin TPQ extends the finite-temperature trace to L=5.

| L | route | u/N | sigma(u/N) | ln Z | relative error in finite ln Z | core·h (sacct) |
|---:|---|---:|---:|---:|---:|---:|
| 2 | smoke-retry | -1.8008253628498 | null | 4.79771374748815 | 0 | 0.00777777778 |
| 3 | production | -1.76767846580397 | null | 9.9251503708511 | 0 | 0.0755555556 |
| 4 | production | -1.75538028877743 | null | 17.1053671187316 | 0 | 0.857777778 |
| 4 | tpq-smoke | -1.75580945020094 | 0.0010195254842963043 | 17.1049539033345 | 2.41571e-05 | 0.02 |
| 5 | tpq-production | -1.74969107074733 | 0.00045762736153418855 | 26.3390018864079 | 3.87727e-05 | 0.163333333 |

The L=5 result is ln Z = 26.3390018864079 ± 0.00200152, versus the exact finite-torus 26.3379806913693; u/N = -1.74969107074733 ± 0.000457627. The L=4 TPQ smoke agreed with accepted dense ED within both bootstrap error bars.

FTLM itself hit a degeneracy-specific estimator wall: the QuSpin Hamiltonian's exact diagonal trace matched dense ED, but M_L=50 and 100 FTLM results were identical and outside their bootstrap budgets. TPQ is the method card's paired finite-temperature remedy and avoids resolving the massively degenerate Ritz spectrum.

The next rung L=6 has D=2^36 and N·D work 2949.12 times L=5. Applying that firm work ratio to the measured L=5 sampling time alone projects 322.297 core·h at 4 CPUs, above the 100 core·h cap, so the ladder terminates legally at L=5. Total cell accounting, including every failed/retry/diagnostic job, is 1.63666667 core·h.

Run TPQ with `campaigns/solvable-benchmark/cells/ising-2d-onsager--ed/submit_ftlm.sh <L> <partition> <HH:MM:SS> <cpus> 20 50 tpq`; regenerate records with `python3 campaigns/solvable-benchmark/cells/ising-2d-onsager--ed/assemble_results.py` and the figure with `python3 campaigns/solvable-benchmark/cells/ising-2d-onsager--ed/plot_ladder.py`.
