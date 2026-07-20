# tfim-chain -- ed (worker report, R2 largest-size round)

- **Result:** COMPLETED. Largest size under caps = **L=34**, e0_per_site = -1.2736925976658213 vs oracle -1.2736925976675666, **rel_err 1.37e-12** (Hermiticity 2.4e-17; at the 1e-12 Lanczos precision floor). Banked L=32 (rel_err 1.2e-15) also carried.
- **L=34 verification:** fetched the salvaged XDiag run (job 10015299_1, 32c, 37.3 core-h) from the remote manifest and compared to the oracle -- no recompute. Method: matrix-free Lanczos, translation k=0 x reflection +1 (spin-flip Z2 unresolved), D=252745368.
- **L=36 frontier attempt (bracketed as infeasible):** needs D halved via the spin-flip Z2. XDiag has no spin-flip constructor -> D~9.5e8 -> ~147 core-h (over 100). QuSpin's zblock resolves it (D~4.77e8, bug-gated at L=20, rel_err 3.5e-16) but its 0.3.7 basis build is SERIAL (98% CPU, 1 core) and unfinished >12 min at L=32 -> projects >3 h at L=36 for construction alone (over the 3 h wall cap). Probe job 10015884.
- **Compute this round:** ~13.6 core-h (QuSpin serial-build diagnosis probe). Verification of L=34 was fetch-only (0 compute). Remote harness-runs dir deleted after final fetch.
- **Stop reason:** neither sanctioned ED tool reaches L=36 under the per-run caps; L=35 is odd (even-L only), so the frontier brackets cleanly at L=34.
