#!/usr/bin/env julia
# toric_dmrg.jl — finite DMRG (ITensorMPS) for the toric code on an LxLy torus or
# cylinder, snaked into a 1D MPS.  Method: skills/method-mps (finite DMRG on a
# quasi-1D cylinder).  Software: ITensorMPS.jl (OpSum autoMPO).
#
# Model (matches .knowledge/solvable/toric-code/ORACLE.md):
#   H = - sum_v A_v - sum_p B_p,  A_v = prod_{i in v} sigma^x_i,  B_p = prod_{i in p} sigma^z_i
#   spin-1/2 on edges.  Commuting-projector stabilizer model, frustration-free:
#   every term is +1 in the ground state => E0 = -(number of terms), e0 = E0/N = -1 exactly.
#   (sigma = 2 S, so a k-edge star/plaquette enters OpSum with coefficient 2^k.)
#
# Geometry:
#   torus    : periodic in x and y.  N = 2*Lx*Ly,  all stars/plaquettes 4-body.
#   cylinder : periodic in y (circumference W=Ly), OPEN in x (length Lx).
#              N = (2*Lx-1)*Ly.  Boundary stars are 3-body.  Exact GS bond
#              dimension across a vertical cut = 2^(Ly-1) (flat toric-code spectrum).
#
# Benchmark observable: energy per site e0 vs exact -1 (campaign default).
# Verification carried alongside: energy variance <H^2>-<H>^2 (~0 for the exact
# stabilizer state) and the mid-chain entanglement entropy S (~ (Ly-1)*ln2 flat).

using ITensors, ITensorMPS
using LinearAlgebra: BLAS
using JSON
using Printf

include(joinpath(@__DIR__, "toric_lattice.jl"))   # pure lattice combinatorics

# ----------------------------------------------------------------------------
# Hamiltonian + DMRG
# ----------------------------------------------------------------------------

# Stop DMRG the instant the variational energy reaches the exact stabilizer GS
# (E = -#terms is the global minimum, so energy>=E_exact always; hitting it to
# tol means we are AT the ground state).  Saves the fixed hold sweeps -> the
# difference between reaching one more circumference and not.
mutable struct ExactStop <: AbstractObserver
    e_target::Float64
    tol::Float64
    min_sweep::Int
end
function ITensorMPS.checkdone!(o::ExactStop; energy, sweep, kwargs...)
    return sweep >= o.min_sweep && abs(energy - o.e_target) / abs(o.e_target) < o.tol
end

function build_H(sites, idx, stars, plaqs)
    os = OpSum()
    for v in stars                              # A_v = prod sigma^x = 2^k prod Sx
        args = Any["Sx"]
        push!(args, idx[v[1]])
        for e in v[2:end]
            push!(args, "Sx"); push!(args, idx[e])
        end
        os += (-(2.0^length(v)), args...)
    end
    for p in plaqs                              # B_p = prod sigma^z = 2^k prod Sz
        args = Any["Sz"]
        push!(args, idx[p[1]])
        for e in p[2:end]
            push!(args, "Sz"); push!(args, idx[e])
        end
        os += (-(2.0^length(p)), args...)
    end
    return MPO(os, sites)
end

"maxdim ramp [4,8,...,cap] + `hold` sweeps at cap, and a matching noise schedule
(strong noise on the ramp to escape low-entanglement local minima — the toric
code on a cylinder gets trapped without it — decaying to 0 for the final holds
so the reported energy is clean-variational)."
function schedules(cap::Int, hold::Int)
    ramp = Int[]
    d = 4
    while d < cap
        push!(ramp, d); d *= 2
    end
    push!(ramp, cap)
    md = vcat(ramp, fill(cap, hold))
    n = length(md)
    nramp = length(ramp)
    # Escape the toric-code local minima with SUSTAINED noise: strong on the ramp
    # (build entanglement), a moderate plateau through the hold sweeps (keep
    # hopping out of 2-site-stationary traps), then a clean noise-free tail so the
    # reported energy is variational.
    tail = min(4, hold)
    noise = map(1:n) do i
        if i <= nramp
            1e-2 / 10.0^(i - 1)          # 1e-2 ... over the ramp
        elseif i <= n - tail
            1e-5                          # sustained escape plateau
        else
            0.0                           # clean-variational polishing
        end
    end
    return md, noise
end

"Product |+> on every edge: +1 eigenstate of every star A_v = prod sigma^x, so
DMRG starts with all stars satisfied and only has to build the plaquette
correlations.  Built by Hadamard on |Up> (no reliance on an X+ statename)."
function plus_init(sites)
    psi = MPS(sites, n -> "Up")
    Hmat = [1.0 1.0; 1.0 -1.0] / sqrt(2)
    for j in eachindex(sites)
        s = sites[j]
        psi[j] = noprime(op(Hmat, s) * psi[j])
    end
    return psi
end

function run_one(spec)                           # spec is JSON.Object (v1) or Dict
    geom = Symbol(spec["geom"])
    Lx = Int(spec["Lx"]); Ly = Int(spec["Ly"])
    cap = Int(spec["maxdim"])
    hold = Int(get(spec, "hold", 5))
    cutoff = Float64(get(spec, "cutoff", 1e-12))
    tag = String(get(spec, "tag", "$(geom)-$(Lx)x$(Ly)"))
    if haskey(spec, "threads")                  # per-run BLAS thread override (scaling probe)
        BLAS.set_num_threads(Int(spec["threads"]))
    end

    edges, idx = build_edges(geom, Lx, Ly)
    N = length(edges)
    stars, plaqs = stabilizers(geom, Lx, Ly)
    nterms = length(stars) + length(plaqs)
    E_exact = -Float64(nterms)
    e0_exact = E_exact / N                      # = -1 for both geometries

    sites = siteinds("S=1/2", N)                # no conserve_qns: toric code breaks Sz
    H = build_H(sites, idx, stars, plaqs)
    init = String(get(spec, "init", "plus"))
    psi0 = init == "plus" ? plus_init(sites) : random_mps(sites; linkdims=min(cap, 32))

    md, noise = schedules(cap, hold)
    nsweeps = length(md)
    cutoffs = fill(cutoff, nsweeps)
    obs = ExactStop(E_exact, 1e-10, findfirst(==(cap), md))  # early stop at exact GS

    @printf("[%s] geom=%s Lx=%d Ly=%d N=%d nterms=%d cap=%d nsweeps<=%d init=%s MPO_maxlink=%d\n",
            tag, geom, Lx, Ly, N, nterms, cap, nsweeps, init, maxlinkdim(H))
    flush(stdout)

    t0 = time()
    energy, psi = dmrg(H, psi0; nsweeps=nsweeps, maxdim=md, cutoff=cutoffs,
                       noise=noise, observer=obs, outputlevel=1)
    wall = time() - t0

    e0 = energy / N
    rel_err = abs(e0 - e0_exact) / abs(e0_exact)
    rel_err_E = abs(energy - E_exact) / abs(E_exact)
    # energy variance <H^2> - <H>^2  (independent convergence proxy; optional at extreme D)
    variance = nothing
    if Bool(get(spec, "variance", true))
        variance = real(inner(H, psi, H, psi)) - energy^2
    end
    # mid-chain entanglement entropy across bond c|c+1 (official ITensors idiom)
    c = div(N, 2)
    orthogonalize!(psi, c)
    _, S, _ = svd(psi[c], (linkind(psi, c - 1), siteind(psi, c)))
    ent = 0.0
    for n in 1:dim(S, 1)
        p = S[n, n]^2
        p > 1e-14 && (ent -= p * log(p))
    end
    mld = maxlinkdim(psi)

    @printf("[%s] DONE wall=%.1fs energy=%.10f E_exact=%.1f e0=%.10f rel_err=%.3e var=%.3e maxlink=%d S=%.6f (ln2*(Ly-1)=%.6f)\n",
            tag, wall, energy, E_exact, e0, rel_err,
            (variance === nothing ? NaN : variance), mld, ent, log(2) * (Ly - 1))
    flush(stdout)

    return Dict(
        "tag" => tag, "geom" => String(geom), "Lx" => Lx, "Ly" => Ly,
        "N_qubits" => N, "n_terms" => nterms,
        "maxdim_cap" => cap, "nsweeps" => nsweeps, "cutoff" => cutoff,
        "energy" => energy, "energy_exact" => E_exact,
        "e0" => e0, "e0_exact" => e0_exact,
        "rel_err" => rel_err, "rel_err_E" => rel_err_E,
        "variance" => variance, "maxlinkdim" => mld,
        "S_center" => ent, "S_expected_flat" => log(2) * (Ly - 1),
        "MPO_maxlinkdim" => maxlinkdim(H),
        "wall_s" => wall, "blas_threads" => BLAS.get_num_threads(),
    )
end

# ----------------------------------------------------------------------------
# Entry
# ----------------------------------------------------------------------------

function main()
    specpath = ""; outdir = "."; threads = 0
    i = 1
    while i <= length(ARGS)
        a = ARGS[i]
        if a == "--spec"; specpath = ARGS[i+1]; i += 2
        elseif a == "--out"; outdir = ARGS[i+1]; i += 2
        elseif a == "--threads"; threads = parse(Int, ARGS[i+1]); i += 2
        else; error("unknown arg $a"); end
    end
    if threads > 0
        BLAS.set_num_threads(threads)
    end
    @printf("julia=%s nthreads(julia)=%d BLAS=%s blas_threads=%d\n",
            string(VERSION), Threads.nthreads(), BLAS.vendor(), BLAS.get_num_threads())
    flush(stdout)

    spec = JSON.parsefile(specpath)
    runs = spec["runs"]
    mkpath(outdir)
    mpath = joinpath(outdir, "manifest.json")
    results = Dict[]
    t_all = time()
    for (k, r) in enumerate(runs)
        @printf("=== run %d/%d ===\n", k, length(runs)); flush(stdout)
        push!(results, run_one(r))
        open(mpath, "w") do io                              # incremental write
            print(io, JSON.json(Dict("status" => "in-progress", "runs" => results,
                                     "blas_threads" => BLAS.get_num_threads())))
        end
    end
    total_wall = time() - t_all
    ok = all(r -> r["rel_err"] < 1e-6 &&
                  (r["variance"] === nothing || abs(r["variance"]) < 1e-4), results)
    open(mpath, "w") do io
        print(io, JSON.json(Dict("status" => ok ? "ok" : "check",
                                 "runs" => results,
                                 "blas_threads" => BLAS.get_num_threads(),
                                 "total_wall_s" => total_wall)))
    end
    @printf("ALL DONE total_wall=%.1fs status=%s\n", total_wall, ok ? "ok" : "check")
    flush(stdout)
end

main()
