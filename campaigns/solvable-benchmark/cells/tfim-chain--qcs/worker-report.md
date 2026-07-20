# tfim-chain × qcs — COMPLETED, frontier L=1024

MPS-circuit VQE (TensorCircuit-NG/JAX-CPU, χ=16, depth-4 HVA, Nelder-Mead after the AD-vs-FD check rejected reverse-AD on truncated-SVD MPS), warm-started from the banked L=128 optimum (HVA angles are L-independent — iter=1 reproduces the converged energy at every size).
Ladder (rel_err vs exact JW oracle, PBC h=J=1, all variational bounds respected): L=64 1.19e-2, L=128 1.01e-2 (banked, verified), L=256 9.15e-3, L=512 8.70e-3, **L=1024 8.50e-3** — residual is the depth-4 ansatz limit, not MPS truncation (χ=16 is exact for depth 4).
Hard wall at L=2048: XLA compile of the unrolled 2L-term Pauli objective grows ≥×4 per doubling (1c series 35/129/450/2447 s; 1c L=1024 TIMEOUT mid-compile at 2:55:28; 8c retry compiled in 4891 s = 2.1× speedup) → 8c L=2048 projects 5.5–7.5 h > 3 h wall, and wider cores break the 100 core·h cap.
Cost this round 15.21 core·h (largest single run 11.25); 3 deviations recorded (incremental manifest writes, warm-start remedy for the stuck cold start, one geometry-changed timeout-retry); remote run dir cleaned after final fetch.
