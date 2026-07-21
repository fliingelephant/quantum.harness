#!/usr/bin/env julia
# lmg_polyopt.jl — certified lower bound on the LMG ground-state energy per spin
# via the moment-SOHS (NPA) hierarchy over the COLLECTIVE su(2) algebra.
#
#   H = -(J/N) S_x^2 - h S_z ,  S_a = (1/2) Σ_i σ^a_i  (total spin), J=1, h=0.5.
#   Observable: e0_per_spin = E0/N ; the SDP objective IS this per-spin energy.
#
# Why this scales to any N:  H is a degree-2 polynomial in the 3 collective spin
# operators, so the moment relaxation over the su(2) algebra is a FIXED, N-INDEPENDENT
# tiny SDP (moment matrix ~10x10 at order 2).  N enters only as a scalar (Casimir +
# coupling).  This is the collective form of the permutation-symmetry reduction the
# method card endorses.  Free-NonCommutative algebra + custom Hermitian eq_constraints.
#
# INTENSIVE variables a = S_a/j, j = N/2 (|a|<=1 => all moments & coeffs O(1)):
#   objective:      e0 = < -(J/4) x^2 - (h/2) z >
#   Casimir:        x^2 + y^2 + z^2 = 1 + 2/N
#   su(2) closure:  [a,[a,b]] = (4/N^2) b   (real double commutators; the Sy orientation
#                   is imaginary and y->-y-invariant for the energy, so it is dropped —
#                   NCTSSoS's free algebra is hardwired real).  => valid certified lower bound.
#
# Usage:  julia --project=<env> lmg_polyopt.jl OUT.jsonl  N1:order1:tol1  N2:order2:tol2 ...
#   tol optional (default = solver default). Writes one JSON line per spec, flushing each.
#
# Software: NCTSSoS.jl #main + Clarabel, Julia 1.12.

using NCTSSoS, Clarabel, Printf
const MOI = NCTSSoS.MOI

"Certified lower bound on e0_per_spin for LMG at system size N, relaxation `order`."
function lmg_bound(N::Float64, order::Int; J=1.0, h=0.5, tol=nothing)
    inv_j2 = 4.0 / (N^2)                       # 1/j^2, j = N/2
    reg, (V,) = create_noncommutative_variables([("S", 1:3)])
    x, y, z = V[1], V[2], V[3]
    Id = one(x)
    ham = -(J/4) * x*x - (h/2) * z             # per-spin energy operator
    dc(a, b) = a*(a*b - b*a) - (a*b - b*a)*a - inv_j2 * b   # [a,[a,b]] - b/j^2
    eqs = [ x*x + y*y + z*z - (1 + 2/N) * Id ]             # Casimir
    for (a, b) in [(z,x),(z,y),(x,y),(x,z),(y,z),(y,x)]
        push!(eqs, dc(a, b))
    end
    pop = polyopt(ham, reg; eq_constraints = eqs)
    opt = tol === nothing ? Clarabel.Optimizer :
        MOI.OptimizerWithAttributes(Clarabel.Optimizer,
            "tol_gap_abs"=>tol, "tol_gap_rel"=>tol, "tol_feas"=>tol,
            "max_iter"=>1000, "verbose"=>false)
    cfg = SolverConfig(optimizer = opt, order = order)
    t0 = time()
    res = cs_nctssos(pop, cfg)
    wall = time() - t0
    blk = maximum(maximum.(res.moment_matrix_sizes))
    return (lb = res.objective, wall = wall, maxblock = blk)
end

function main(args)
    outpath = args[1]
    specs = args[2:end]
    open(outpath, "w") do io
        for spec in specs
            parts = split(spec, ':')
            N = parse(Float64, parts[1]); order = parse(Int, parts[2])
            tol = length(parts) >= 3 ? parse(Float64, parts[3]) : nothing
            r = lmg_bound(N, order; tol = tol)
            rec = @sprintf(
                "{\"N\": %.6e, \"order\": %d, \"tol\": %s, \"lb\": %.16g, \"maxblock\": %d, \"wall_s\": %.3f}",
                N, order, tol === nothing ? "null" : @sprintf("%.1e", tol), r.lb, r.maxblock, r.wall)
            println(io, rec); flush(io)
            @printf("N=%.3e order=%d tol=%s  lb=%.16g  maxblock=%d  wall=%.2fs\n",
                    N, order, tol === nothing ? "def" : @sprintf("%.0e",tol), r.lb, r.maxblock, r.wall)
            flush(stdout)
        end
    end
end

main(ARGS)
