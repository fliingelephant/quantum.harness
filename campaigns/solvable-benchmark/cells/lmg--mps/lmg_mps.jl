# lmg_mps.jl — finite DMRG for the Lipkin–Meshkov–Glick model via an explicit
# long-range (all-to-all) matrix-product operator.
#
#   H = -(J/N) S_x^2 - h S_z ,   S_a = (1/2) Σ_i σ^a_i   (collective spin, J,h ≥ 0)
#
# The all-to-all coupling has CONSTANT strength, so
#   -(J/N) S_x^2 = -(J/4) I - (2J/N) Σ_{i<j} s^x_i s^x_j ,   s^a = σ^a/2 ,
# which is representable by a bond-dimension-3 finite-state-machine MPO built in
# O(N) (levels: 1=start, 2=carry-s^x, 3=done).  The honest MPS size lever is the
# number of physical spins N; the oracle gives the exact e0/spin at each finite N
# from the j=N/2 tridiagonal collective block.
#
# Usage:
#   julia --project=. lmg_mps.jl --N 100 --D 32 --h 0.5 --J 1.0 --out run.json
#   julia --project=. lmg_mps.jl --selftest           # gen vs fsm vs oracle @ small N

using MPSKit, TensorKit, KrylovKit, LinearAlgebra, JSON, Printf, Dates

BLAS.set_num_threads(parse(Int, get(ENV, "OMP_NUM_THREADS", "4")))

# ---------- spin-1/2 operators (s = σ/2) ----------
const SXM = ComplexF64[0 0.5; 0.5 0]
const SZM = ComplexF64[0.5 0; 0 -0.5]
const IDM = ComplexF64[1 0; 0 1]
sx() = TensorMap(copy(SXM), ℂ^2 ← ℂ^2)
sz() = TensorMap(copy(SZM), ℂ^2 ← ℂ^2)
id2() = TensorMap(copy(IDM), ℂ^2 ← ℂ^2)

# wrap a 2×2 physical-operator matrix into an MPOTensor with trivial (ℂ^1) bonds
function mpo_op(M::AbstractMatrix)
    A = zeros(ComplexF64, 1, 2, 2, 1)
    A[1, :, :, 1] .= M
    return TensorMap(A, (ℂ^1 ⊗ ℂ^2) ← (ℂ^2 ⊗ ℂ^1))
end

# ---------- exact oracle: e0/spin from the j=N/2 collective tridiagonal block ----------
function oracle_e0(N::Int, J::Float64, h::Float64)
    j = N / 2
    m = collect(-j:1.0:j)                      # m_x eigenvalues, length N+1
    d = -(J / N) .* m .^ 2
    e = [-(h / 2) * sqrt(j * (j + 1) - m[k] * (m[k] + 1)) for k in 1:(length(m) - 1)]
    E0 = eigvals(SymTridiagonal(d, e), 1:1)[1] # lowest eigenvalue (bisection, O(N))
    return E0 / N
end

# ---------- H as a bond-3 finite-state-machine MPO (O(N) build) ----------
# full H including the -(J/4) constant, distributed as c·I per site (Σ_i c = -J/4)
function build_H_fsm(N::Int, J::Float64, h::Float64)
    c = -J / (4N)
    ON  = mpo_op(-h .* SZM .+ c .* IDM)         # onsite: -h s^z + c I
    SX1 = mpo_op(SXM)                            # open a pair (α = 1)
    SX2 = mpo_op((-2J / N) .* SXM)               # close a pair (β = -2J/N)
    one_c = one(ComplexF64)
    Wint = Matrix{Any}(missing, 3, 3)
    Wint[1, 1] = one_c; Wint[1, 2] = SX1; Wint[1, 3] = ON
    Wint[2, 2] = one_c; Wint[2, 3] = SX2
    Wint[3, 3] = one_c
    Wl = Matrix{Any}(missing, 1, 3); Wl[1, 1] = one_c; Wl[1, 2] = SX1; Wl[1, 3] = ON
    Wr = Matrix{Any}(missing, 3, 1); Wr[1, 1] = ON; Wr[2, 1] = SX2; Wr[3, 1] = one_c
    Ws = Vector{Matrix{Any}}(undef, N)
    Ws[1] = Wl; Ws[N] = Wr
    for i in 2:(N - 1)
        Ws[i] = Wint            # shared reference (constructor reads, never mutates)
    end
    return FiniteMPOHamiltonian(Ws)
end

# ---------- H via the documented generator form (O(N^2); cross-check only) ----------
function build_H_gen(N::Int, J::Float64, h::Float64)
    c = -J / (4N)
    chain = fill(ℂ^2, N)
    terms = Pair[]
    for i in 1:N, k in (i + 1):N
        push!(terms, (i, k) => (-2J / N) * (sx() ⊗ sx()))
    end
    for i in 1:N
        push!(terms, i => (-h) * sz() + c * id2())
    end
    return FiniteMPOHamiltonian(chain, terms...)
end

# symmetry-broken product state along the mean-field direction (cosθ = h/J in the
# broken phase): a bond-1 MPS that seeds DMRG near one cat branch, lifting the
# near-degeneracy that slows random-init Lanczos at large N.  DMRG2 grows the bond.
function polarized_mps(N::Int, h::Float64, J::Float64)
    θ = h < J ? acos(h / J) : 0.0
    v = ComplexF64[cos(θ / 2), sin(θ / 2)]        # 0.866|↑⟩ + 0.5|↓⟩ at h/J=0.5
    A = zeros(ComplexF64, 1, 2, 1); A[1, :, 1] .= v
    t = TensorMap(A, (ℂ^1 ⊗ ℂ^2) ← ℂ^1)
    return FiniteMPS([copy(t) for _ in 1:N])
end

# ---------- DMRG ----------
function run_dmrg(H, N::Int, D::Int; maxiter::Int=200, tol::Float64=1e-11, verbose::Bool=true,
                  init::String="random", h::Float64=0.5, J::Float64=1.0)
    ψ0 = init == "polarized" ? polarized_mps(N, h, J) : FiniteMPS(N, ℂ^2, ℂ^D)
    sweep = Ref(0)
    fin = function (iter, ψ, H, envs)
        sweep[] = iter
        if verbose
            E = real(expectation_value(ψ, H))
            @printf("  [sweep %3d] E/N = %.14f\n", iter, E / N)
            flush(stdout)
            # per-sweep partial manifest: a walltime kill never loses a finished sweep
            open("partial_N$(N)_D$(D).json", "w") do f
                write(f, JSON.json(Dict("N"=>N, "D"=>D, "sweep"=>iter, "E_total"=>E,
                                        "e0_per_spin"=>E / N, "timestamp"=>string(now())), 2))
            end
        end
        return (ψ, envs)
    end
    alg = DMRG2(; trscheme=truncrank(D), tol=tol, maxiter=maxiter, verbosity=1, finalize=fin)
    ψ, envs, ϵ = find_groundstate(ψ0, H, alg)
    E = real(expectation_value(ψ, H))
    maxbond = maximum(dim, [left_virtualspace(ψ, i) for i in 1:N])
    return (; E, ϵ, sweeps=sweep[], maxbond, ψ)
end

# ---------- selftest: gen vs fsm vs oracle at small N ----------
function selftest()
    J, h = 1.0, 0.5
    for N in (6, 8, 12)
        orc = oracle_e0(N, J, h)
        rg = run_dmrg(build_H_gen(N, J, h), N, 16; verbose=false)
        rf = run_dmrg(build_H_fsm(N, J, h), N, 16; verbose=false)
        eg, ef = rg.E / N, rf.E / N
        @printf("N=%2d  oracle=%.12f  gen=%.12f (%.1e)  fsm=%.12f (%.1e)  gen-fsm=%.1e\n",
                N, orc, eg, abs(eg - orc) / abs(orc), ef, abs(ef - orc) / abs(orc), abs(eg - ef))
        @assert abs(eg - orc) / abs(orc) < 1e-8 "generator MPO disagrees with oracle at N=$N"
        @assert abs(ef - orc) / abs(orc) < 1e-8 "FSM MPO disagrees with oracle at N=$N"
    end
    println("SELFTEST_OK")
end

# ---------- single-point runner (writes one manifest) ----------
function run_point(N::Int, D::Int, h::Float64, J::Float64, mpo::String,
                   maxiter::Int, tol::Float64, out::String; verbose::Bool=true, init::String="random")
    @printf(">>> N=%d D=%d h=%.4f mpo=%s init=%s  %s\n", N, D, h, mpo, init, string(now())); flush(stdout)
    t_build = @elapsed H = mpo == "gen" ? build_H_gen(N, J, h) : build_H_fsm(N, J, h)
    @printf("    MPO built (%s) in %.2f s\n", mpo, t_build); flush(stdout)
    t_phys = @elapsed r = run_dmrg(H, N, D; maxiter=maxiter, tol=tol, verbose=verbose, init=init, h=h, J=J)
    e0 = r.E / N
    orc = oracle_e0(N, J, h)
    rel = abs(e0 - orc) / abs(orc)
    @printf("    DONE e0=%.14f oracle=%.14f rel=%.3e sweeps=%d maxbond=%d eps=%.2e build=%.1fs phys=%.1fs\n",
            e0, orc, rel, r.sweeps, r.maxbond, r.ϵ, t_build, t_phys); flush(stdout)
    manifest = Dict(
        "N"=>N, "D"=>D, "h"=>h, "J"=>J, "mpo"=>mpo,
        "observable"=>"e0_per_spin", "value"=>e0, "oracle"=>orc, "rel_err"=>rel,
        "E_total"=>r.E, "epsilon"=>r.ϵ, "sweeps"=>r.sweeps, "maxbond"=>r.maxbond,
        "wall_build_s"=>t_build, "wall_physics_s"=>t_phys,
        "blas_threads"=>BLAS.get_num_threads(), "tol"=>tol, "maxiter"=>maxiter,
        "timestamp"=>string(now()))
    open(out, "w") do f; write(f, JSON.json(manifest, 2)); end
    @printf("    wrote %s\n", out); flush(stdout)
    return manifest
end

# ---------- arg parsing ----------
function parseargs(argv)
    o = Dict{String,Any}("N"=>100, "D"=>32, "h"=>0.5, "J"=>1.0,
                         "maxiter"=>200, "tol"=>1e-11, "mpo"=>"fsm",
                         "out"=>"run.json", "selftest"=>false, "sweep"=>"", "init"=>"random")
    i = 1
    while i <= length(argv)
        a = argv[i]
        if a == "--selftest"; o["selftest"] = true; i += 1
        elseif a == "--init"; o["init"] = argv[i+1]; i += 2
        elseif a == "--N"; o["N"] = parse(Int, argv[i+1]); i += 2
        elseif a == "--D"; o["D"] = parse(Int, argv[i+1]); i += 2
        elseif a == "--h"; o["h"] = parse(Float64, argv[i+1]); i += 2
        elseif a == "--J"; o["J"] = parse(Float64, argv[i+1]); i += 2
        elseif a == "--maxiter"; o["maxiter"] = parse(Int, argv[i+1]); i += 2
        elseif a == "--tol"; o["tol"] = parse(Float64, argv[i+1]); i += 2
        elseif a == "--mpo"; o["mpo"] = argv[i+1]; i += 2
        elseif a == "--out"; o["out"] = argv[i+1]; i += 2
        elseif a == "--sweep"; o["sweep"] = argv[i+1]; i += 2  # "N:D N:D ..." runs each
        else; error("unknown arg $a"); end
    end
    return o
end

function main()
    o = parseargs(ARGS)
    @printf("LMG DMRG  blas=%d  julia=%s  %s\n", BLAS.get_num_threads(), string(VERSION), string(now()))
    flush(stdout)
    if o["selftest"]
        selftest(); return
    end
    h, J = o["h"], o["J"]
    if !isempty(o["sweep"])
        # validate the MPO first (gen vs fsm vs oracle), then run each N:D point
        selftest()
        for tok in split(strip(o["sweep"]))
            ND = split(tok, ':'); N = parse(Int, ND[1]); D = parse(Int, ND[2])
            run_point(N, D, h, J, o["mpo"], o["maxiter"], o["tol"],
                      "run_N$(N)_D$(D).json"; init=o["init"])
        end
        println("SWEEP_DONE"); return
    end
    run_point(o["N"], o["D"], h, J, o["mpo"], o["maxiter"], o["tol"], o["out"]; init=o["init"])
end

main()
