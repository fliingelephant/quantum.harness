# aklt_peps.jl -- AKLT spin-1 chain via PEPS/CTMRG (method-peps / using-pepskit route)
# against the exact oracle (cell aklt-chain--peps).
#
# METHOD.  The AKLT ground state is the EXACT bond-dimension-2 valence-bond-solid
# MPS.  An MPS is the 1D (Lx x 1) special case of a PEPS, so we embed the chain
# as an InfinitePEPS with a TRIVIAL vertical bond (dim 1) and horizontal bond
# D=2 -- an infinite stack of *decoupled* AKLT chains, tiled over the 2D square
# lattice -- and contract it with CTMRG.  This is exactly the exact-tensor ->
# CTMRG -> machine-exact playbook of the banked toric-code--peps cell.  Because
# D is fixed at the exact value 2, the environment dimension chi_env is a pure
# COST knob: accuracy saturates machine-exact once chi_env is large enough to
# hold the (rank <= D^2 = 4) horizontal boundary fixed point.  Frontier axis =
# chi_env.  The physical system is already the thermodynamic limit (infinite in
# both directions).
#
# TENSOR.  PEPSTensor is  P <- N (x) E (x) S (x) W  with S=N', W=E'.  We set
# N=S=C^1 (trivial vertical) and E=C^2, W=(C^2)' (the AKLT bond), and load the
# exact AKLT MPS matrix A^p[w,e] (left=west, right=east) into T[p,1,e,1,w].
# The double-layer horizontal channel is then exactly the AKLT transfer matrix
# E = sum_p A^p (x) conj(A^p), eigenvalues {1, -1/3, -1/3, -1/3} (verified in the
# pre-CTMRG bug gate below).
#
# OBSERVABLES.  Primary (genuinely CTMRG-measured through the converged env):
#   e0/site  = <h> on a horizontal bond,  h = S.S + (1/3)(S.S)^2   (oracle -2/3)
#   szsz_r1  = <Sz_i Sz_{i+1}>                                      (oracle -4/9)
# Also (chi-independent, exact) from the horizontal transfer matrix built from
# the same PEPS tensor -- the vertical env is trivial so this IS the converged
# contraction object:  szsz_r2 (oracle 4/27) and string order O^z (oracle -4/9).
# szsz_r2 is ALSO attempted as a direct distance-2 CTMRG measurement.
#
# Oracle conventions: .knowledge/solvable/aklt-chain/ORACLE.md ; matrices copied
# verbatim from aklt-chain/oracle.py (physical basis S^z = +1, 0, -1).
#
# Usage: julia --project=julia-env aklt_peps.jl <out.json> <chi...>

using LinearAlgebra
using TensorKit, PEPSKit
using Printf
BLAS.set_num_threads(parse(Int, get(ENV, "SLURM_CPUS_PER_TASK", "1")))

# ---- spin-1 local operators (oracle convention; basis S^z = +1, 0, -1) -------
const Pspace = ComplexSpace(3)
const s2 = sqrt(2.0)
const SPm = ComplexF64[0 s2 0; 0 0 s2; 0 0 0]          # S^+
const SMm = collect(SPm')                              # S^-
const SXm = 0.5 * (SPm + SMm)
const SYm = 0.5im * (SMm - SPm)
const SZm = ComplexF64[1 0 0; 0 0 0; 0 0 -1]
const SZVAL = [1.0, 0.0, -1.0]
Sx = TensorMap(SXm, Pspace, Pspace)
Sy = TensorMap(SYm, Pspace, Pspace)
Sz = TensorMap(SZm, Pspace, Pspace)

# two-site bond operator h = S.S + (1/3)(S.S)^2  (S.S is symmetric -> no site-order pitfall)
const SS = Sx ⊗ Sx + Sy ⊗ Sy + Sz ⊗ Sz
const HBOND = SS + (1 / 3) * (SS * SS)
const SZSZ = Sz ⊗ Sz

# ---- exact AKLT MPS matrices A^p[left=w, right=e] (oracle.py, basis +1,0,-1) --
const A_PLUS  =  sqrt(2 / 3) * ComplexF64[0 1; 0 0]
const A_ZERO  = -sqrt(1 / 3) * ComplexF64[1 0; 0 -1]
const A_MINUS = -sqrt(2 / 3) * ComplexF64[0 0; 1 0]
const A_MATS = [A_PLUS, A_ZERO, A_MINUS]

# ---- InfinitePEPS: decoupled-chains embedding (trivial vertical bond) ---------
const Nspace = ComplexSpace(1)     # vertical (north/south) -- trivial
const Espace = ComplexSpace(2)     # horizontal (east/west) -- AKLT bond D=2
function aklt_peps()
    data = zeros(ComplexF64, 3, 1, 2, 1, 2)      # [p, N, E, S, W]
    for p in 1:3, e in 1:2, w in 1:2
        data[p, 1, e, 1, w] = A_MATS[p][w, e]    # A^p[west,east]
    end
    return InfinitePEPS(TensorMap(data, Pspace ← Nspace ⊗ Espace ⊗ Nspace' ⊗ Espace'))
end

# ---- transfer-matrix observables (replicates oracle.py math exactly) ---------
# Built from the SAME A-matrices carried by the PEPS tensor.  For the decoupled-
# chains network the vertical CTMRG env is trivial, so the horizontal transfer
# matrix IS the converged contraction channel -> these are the exact PEPS values.
function tm_observables()
    T   = sum(kron(A, conj(A))                    for A in A_MATS)
    Tsz = sum(SZVAL[m] * kron(A_MATS[m], conj(A_MATS[m])) for m in 1:3)
    Tu  = sum(cis(pi * SZVAL[m]) * kron(A_MATS[m], conj(A_MATS[m])) for m in 1:3)
    Fr = eigen(T);            ir = argmax(real.(Fr.values)); rv = Fr.vectors[:, ir]
    Fl = eigen(permutedims(T)); il = argmax(real.(Fl.values)); lv = Fl.vectors[:, il]
    nrm = sum(lv .* rv)
    szsz(r) = real((transpose(lv) * Tsz * (T^(r - 1)) * Tsz * rv) / nrm)
    string_order() = real((transpose(lv) * Tsz * (Tu^31) * Tsz * rv) / nrm)
    evals = sort(real.(Fr.values); rev = true)
    return (evals = evals, szsz1 = szsz(1), szsz2 = szsz(2), string = string_order())
end

# ---- direct CTMRG expectation of a horizontal operator on sites (1,1),(1,1+d) -
function measure_pair(psi, env, O, d)
    H = LocalOperator(fill(Pspace, 1, 1),
                      (CartesianIndex(1, 1), CartesianIndex(1, 1 + d)) => O)
    return real(expectation_value(psi, H, env))
end

# ---- minimal JSON writer (no deps; incremental, survives a walltime kill) -----
jesc(s) = replace(string(s), "\\" => "\\\\", "\"" => "\\\"", "\n" => "\\n")
function tojson(x)
    x isa Dict         ? "{" * join(["\"$(jesc(k))\":$(tojson(v))" for (k, v) in x], ",") * "}" :
    x isa AbstractVector ? "[" * join(tojson.(x), ",") * "]" :
    x isa AbstractString ? "\"$(jesc(x))\"" :
    x isa Bool         ? (x ? "true" : "false") :
    x isa Real         ? ((isnan(x) || isinf(x)) ? "null" : string(x)) : "\"$(jesc(x))\""
end

const OR_E   = -2 / 3
const OR_SZ1 = -4 / 9
const OR_SZ2 =  4 / 27
const OR_STR = -4 / 9
relerr(v, o) = abs(v - o) / abs(o)

function main()
    out  = length(ARGS) >= 1 ? ARGS[1] : "out/result.json"
    chis = length(ARGS) >= 2 ? parse.(Int, ARGS[2:end]) : [2, 4, 8, 16]
    println("PEPSKit ", pkgversion(PEPSKit), "  TensorKit ", pkgversion(TensorKit),
            "  BLAS_threads=", BLAS.get_num_threads())
    println("AKLT chain -> decoupled-chains InfinitePEPS (D=2, trivial vertical); chi sweep = ", chis)
    flush(stdout)
    psi = aklt_peps()

    # --- BUG GATE (pre-CTMRG): transfer-matrix spectrum + correlators vs oracle
    tm = tm_observables()
    @printf("BUG GATE  transfer evals = %s  (exact {1,-1/3,-1/3,-1/3})\n",
            string(round.(tm.evals; digits = 12)))
    @printf("BUG GATE  szsz_r1=%.15f (%.2e)  szsz_r2=%.15f (%.2e)  string=%.15f (%.2e)\n",
            tm.szsz1, relerr(tm.szsz1, OR_SZ1), tm.szsz2, relerr(tm.szsz2, OR_SZ2),
            tm.string, relerr(tm.string, OR_STR)); flush(stdout)
    @assert relerr(tm.szsz1, OR_SZ1) < 1e-10 "szsz_r1 gate failed"
    @assert relerr(tm.szsz2, OR_SZ2) < 1e-10 "szsz_r2 gate failed"
    @assert relerr(tm.string, OR_STR) < 1e-10 "string gate failed"
    @assert abs(tm.evals[1] - 1.0) < 1e-10 "leading transfer eval != 1"

    results = Any[]
    meta = Dict(
        "model" => "aklt-chain", "method" => "peps",
        "software" => "PEPSKit.jl $(pkgversion(PEPSKit)) + TensorKit.jl $(pkgversion(TensorKit))",
        "embedding" => "decoupled-chains InfinitePEPS: P=C^3, vertical bond=C^1 (trivial), horizontal bond=C^2 (exact AKLT D=2)",
        "oracle" => Dict("e0_per_site" => OR_E, "szsz_r1" => OR_SZ1, "szsz_r2" => OR_SZ2, "string_order" => OR_STR),
        "transfer_matrix" => Dict("evals" => tm.evals, "szsz_r1" => tm.szsz1, "szsz_r2" => tm.szsz2, "string_order" => tm.string))
    writeout() = open(out, "w") do io
        write(io, tojson(Dict("meta" => meta, "runs" => results)))
    end
    writeout()

    for chi in chis
        t0 = time()
        local e, sz1, sz2, nit, resid, ok, err
        try
            env0 = CTMRGEnv(randn, ComplexF64, psi, ComplexSpace(chi))
            env, info = leading_boundary(env0, psi; tol = 1e-10, maxiter = 300, verbosity = 1)
            e   = measure_pair(psi, env, HBOND, 1)     # energy per site (1 bond/site)
            sz1 = measure_pair(psi, env, SZSZ, 1)      # <Sz_i Sz_{i+1}>
            sz2 = try; measure_pair(psi, env, SZSZ, 2); catch; NaN; end   # distance-2 (may be unsupported)
            nit   = try; Int(info.iterations); catch; -1; end
            resid = try; Float64(info.convergence); catch;
                    try; Float64(info.norm_change); catch; NaN; end; end
            ok = true; err = ""
        catch ex
            e = NaN; sz1 = NaN; sz2 = NaN; nit = -1; resid = NaN; ok = false
            err = sprint(showerror, ex)
        end
        dt = time() - t0
        push!(results, Dict(
            "chi_env" => chi,
            "e0_per_site" => e, "rel_err_e0" => relerr(e, OR_E),
            "szsz_r1" => sz1, "rel_err_szsz1" => relerr(sz1, OR_SZ1),
            "szsz_r2_ctmrg" => sz2, "rel_err_szsz2_ctmrg" => relerr(sz2, OR_SZ2),
            "iterations" => nit, "residual" => resid, "wall_s" => dt, "ok" => ok, "error" => err))
        @printf("chi=%-5d e0/site=%.15f rel=%.3e | szsz1=%.15f rel=%.3e | szsz2(ctmrg)=%.15f | iter=%s resid=%.2e %.1fs\n",
                chi, e, relerr(e, OR_E), sz1, relerr(sz1, OR_SZ1), sz2, string(nit), resid, dt); flush(stdout)
        writeout()      # incremental: a walltime kill only loses the top chi point
    end
    println("sweep complete; wrote ", out)
end

main()
