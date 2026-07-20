# toric-code × mps — worker report

Method card scope covers quasi-1D cylinders, so the toric code ran as finite DMRG (ITensorMPS.jl) on L×L cylinders (periodic circumference), with torus L=2,3 as the oracle bug-gate (E₀=−2L² matched to 7e−16). Convergence required escaping stabilizer local minima: |+⟩^N init + sustained-noise sweeps + early-stop at the exact GS energy; bond dim set to the exact Schmidt rank D=2^(L−1), verified by maxlinkdim=D* and flat S_mid=(L−1)·ln2 (= L·ln2 − γ, γ=ln2 the TEE).
Frontier: L=9 cylinder (N=153, D=256) — e₀ = −0.9999999999945 vs −1, rel_err 5.5e−12, 1207 s on 64 cores (job 10018320, debug partition, moved there by orchestrator; i64m512u saturated).
L=10 (D=512) is cap-excluded by measured rate (≈9.9× W9 → 190–210 core·h at 64c > 100; > 3 h wall at ≤32c) — recorded stop, no discretionary give-up.
Total 36.8 core·h of the 200 fuse; remote dir deleted after final fetch.
