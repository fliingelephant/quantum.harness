COMPLETED — hubbard-1d-lieb-wu × mps: VUMPS (MPSKit.jl) infinite 2-site cell, U/t=4 half filling; frontier D=256 converged to bnorm 9.7e-11 ≤ 1e-10 via a checkpoint-resume chain (2:40 @ 16c i64m512r + 4 debug legs), e₀ = −0.5737278419 vs Lieb–Wu −0.5737293679 → rel_err 2.66e-6 = finite-D truncation on the banked D^−2.4 ladder trend (D=128: 1.37e-5).
Validation D=64 rerun bit-identical to the banked round (rel_err 7.2e-5); resume machinery proven by a D=8 interrupt/resume smoke matching the scratch fixed point to 6e-15.
Measured 16-vs-4-thread speedup only 1.3–1.7× (small parity blocks), so D=512 (≥240 core·h projected) is unaffordable under the 200 core·h cell fuse — stopped at the converged D=256 frontier.
Round-2 spend 66.8 core·h sacct-exact (cell lifetime 98.0/200); every run ≤ 2:41 wall and ≤ 42.8 core·h, caps respected.
Scripts + per-leg rungs/logs in this dir (round2-results/), banked ladder retained in salvage-results/, remote dirs deleted after final fetch.
