# hubbard-1d-lieb-wu × ltrg — COMPLETED (frontier round)

LTRG (ITensors.jl, single-layer linear cooling) at thermodynamic L=8192, Dc=150, τ→0∈{0.05,0.025}: u(β) tracks Lieb–Wu to β=32; T² fit over the blind-gated window (β=24,32; a=0.640≈πc/6v) gives e₀=−0.573958 vs oracle −0.5737294 → **rel_err 4.0e-4** (raw β=32: 6.9e-4; MAIN/DEEP β=24 cross-agree to 1.3e-5).
Frontier wall characterized: β=40,48 reached but fail blind gates — bond asymmetry |e_ab−e_ba| jumps 9.2e-4→4.1e-3 and the effective T² coefficient 0.64→9.8 (accumulated SVD truncation, drift below e₀); next rung Dc≥300 costs ~26 h wall (Dc³ scaling) > 3 h cap → stop.
Engine validated: U=0 exact free-fermion match to pure Trotter accuracy (1.3e-3 at τ=0.05, c=−0.50); banked salvage point reproduced to 3e-5 absolute.
Jobs (hpc2 a128m512u): 10015911/12/13 validation+probe, 10016058 MAIN 92.4 core·h, 10016059 DEEP 89.5 core·h — total ≈197 core·h; evidence: grid-main.csv, grid-deep.csv, frontier_u_vs_beta.png, results/, run.log.
