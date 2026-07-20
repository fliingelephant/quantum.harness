# hubbard-1d-lieb-wu × qmc — COMPLETED (round 3, wide-short reset)

CPMC-Lab 2.0 (constrained-path AFQMC, MATLAB) on hpc2. Banked ladder verified (L=6/14/30/62, rel_err 6.5e-2 → 3.3e-4 tracking 1/L²); frontier pushed to L=254 = largest size whose full bias grid (δτ→0, N_wlk→∞, β_eq=80 windowed) fits ≤3 h/chain at the measured 1.427e-2 s/(step·walker).
Frontier: 67 one-core chains (jobs 10016146 + 10016782), joint windowed 2D fit → e₀ = −0.572547 ± 1.0e-3 vs Lieb–Wu −0.573729, rel_err 2.06e-3 (1.2σ, CP constraint bias included); walker line flat (pop-control bias ≤ 7e-4/site), residual = Trotter curvature beyond δτ² — irreducible in CPMC-Lab under the caps.
Round spend 121.97 core·h actual (calib 0.82 + a128 probe 0.14 + frontier 63.62 + walker-line 57.39); every run ≤ 100 core·h and ≤ 2:50 wall requested; remote env + this cell's result dirs deleted after final fetch.
Artifacts: result.json, run.log, plan_run.py / run_plan.sh / aggregate.py / analyze_convergence.py / finalize.py, plans plan-*.json, fetched runs under results/hubbard-1d-lieb-wu--qmc-{calib-r3,L254-frontier-r3,L254-walkerline-r4,a128-probe}.
