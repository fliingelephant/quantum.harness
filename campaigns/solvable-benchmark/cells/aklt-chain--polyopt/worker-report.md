# aklt-chain--polyopt

COMPLETED. Order-2 moment-SOHS (NCTSSoS.jl main + Clarabel, free-NC spin-1 encoding with onsite Casimir+cubic) certifies e0/site >= -3/4 — the bond-parabola vertex, not the exact -2/3: the su(2) commutators needed to quantize S_i·S_j to {-2,-1,+1} are skew-Hermitian and inexpressible in the self-adjoint moment form, so non-commuting frustration-free AKLT plateaus at -3/4 (contrast: commuting toric code was exact at order 2). Bound is L-independent, valid, rel_err = 0.125 by construction.
Frontier L=32768 (job 10022396): e0_lb/site = -0.74999999 in 2:21 wall / 18.8 core·h (32766 cliques, max block 64, 50 GB). Ceilings mapped: encoding hard-limit L=65535 (16-bit site field in UInt64 words; L=65536 fails), compute ~O(L^1.9) assembly binds first under the 3h wall.
Validation L=64/4096 both -0.75 (bug gate passed, 0.70 core·h). Total 23.91 / 200 core·h (sacct-exact, all 7 jobs incl. cancelled probes).
Artifacts: aklt_polyopt.jl (ENV-driven driver), aklt.sbatch (template), results/*/manifest-L*.json, run.log.
