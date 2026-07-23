#!/usr/bin/env julia
# sff_peps_tm.jl — self-dual kicked-Ising spectral form factor via the SPACE
# transfer matrix of the 2D space-time Floquet tensor network (PEPS / 2D-TN
# contraction route, method-peps).
#
#   U_F = K D,  K = ⊗_j e^{-i b σx},  D = diag_z e^{-i Ez(s)},
#   Ez(s) = J Σ_j s_j s_{j+1} + Σ_j h_j s_j,   s_j = ±1, PBC, self-dual J=b=π/4.
#
# Observable:  K(t) = ⟨ |tr U_F^t[h]|² ⟩_h   (disorder-averaged SFF, h~U(-π,π)).
#
# tr U_F^t is the contraction of the L×t space-time network on a torus. Its SPACE
# transfer matrix (time-boundary bond = the t horizontal legs) is
#   𝕋_j = diag(A_j)·B,  A_j(S)=κ_S e^{-i h_j M_S},  B[S,S']=Π_a e^{-iJ S_a S'_a}
# κ_S = Π_a ⟨S_a|e^{-ibσx}|S_{a+1}⟩ (time-periodic), M_S=Σ_a S_a, S∈{±1}^t.
#   tr U_F^t = Tr[ 𝕋_1 ⋯ 𝕋_L ]              (single realization; = ED, bug gate)
# Disorder-averaging (h_j i.i.d. U(-π,π) ⇒ ⟨e^{-ihΔM}⟩=δ_{ΔM,0}) factorizes over
# sites into the averaged DOUBLED transfer matrix on the (S,S̄) doubled bond:
#   𝕄 = diag(⟨𝔸⟩)·𝔹,  ⟨𝔸⟩(S,S̄)=κ_S κ_S̄^* δ_{M_S,M_S̄},  𝔹=B⊗B^*   (4^t×4^t)
#   K(t) = Tr[𝕄^L] = Σ_k μ_k^L   →  exact at ANY L incl. L→∞ (Σ over |μ_k|=1).
# δ_{M_S,M_S̄} is a U(1) (magnetization) symmetry block: 𝕄 acts within
# V₀={(S,S̄):M_S=M_S̄}, dim C(2t,t) — the card's "symmetry blocks" size lever.
# 𝔹=g^{⊗t}⊗ḡ^{⊗t} is applied leg-by-leg (kernel fusion) so a matvec is O(t·4^t)
# instead of forming/storing the 4^t×4^t matrix — the frontier size lever.
#
# BKP (Phys. Rev. Lett. 121, 264101): lim_{L→∞} K(t)=2t−1 (t odd ≤5), 2t (t odd ≥7).
#
# PEPSKit leading_boundary/CTMRG returns the DOMINANT environment eigenvalue
# (free-energy density = leading transfer eigenvalue → 1 here) and cannot resolve
# the unit-eigenvalue DEGENERACY that IS the SFF ramp. The unit eigenvalues are
# all EXACTLY 1 (dense t≤8: K(t,L) flat in L), so single-vector Krylov ALSO
# fails — it collapses degenerate copies (t=3: 1.0 vs exact 5.0; t=8: 10.0004 vs
# exact dense 18.00044; kept in manifests as the negative control). The correct
# 2D-TN frontier primitive is BLOCK subspace iteration (M_ritz_block below):
# multiplicity of eigenvalue 1 = the TL SFF. Dense LAPACK covers the ladder t≤8.

using LinearAlgebra
using KrylovKit
using JSON
using Printf

const J0 = pi/4
const B0 = pi/4

# ---- building blocks (basis matches oracle: time-slice a = bit a, LSB first) ----
function columns(t::Int)
    S = Array{Int}(undef, 1<<t, t)
    for p in 0:(1<<t)-1, a in 1:t
        S[p+1, a] = 1 - 2*((p >> (a-1)) & 1)
    end
    S, vec(sum(S, dims=2))
end

kick2(b) = [cos(b) (-im*sin(b)); (-im*sin(b)) cos(b)]   # ⟨s|e^{-ibσx}|s'⟩, 1↔+1 2↔-1
g2mat(J) = [exp(-im*J) exp(im*J); exp(im*J) exp(-im*J)]  # ZZ bond gate on ±1 legs

function kappa_col(S, b)
    κ2 = kick2(b); t = size(S,2)
    idx(s) = (1 - s) ÷ 2 + 1
    out = ones(ComplexF64, size(S,1))
    for p in 1:size(S,1), a in 1:t
        out[p] *= κ2[idx(S[p,a]), idx(S[p,(a % t)+1])]
    end
    out
end

Bmat(S, J) = exp.(-im*J .* (S * transpose(S)))          # B[i,k]=Π_a e^{-iJ S_ia S_ka}

# ---- ED reference (basis-independent trace; matches oracle), for the bug gate ----
function uf_ed(L, J, b, h)
    I2=[1.0 0; 0 1.0]; X=[0.0 1; 1 0]; Z=[1.0 0; 0 -1]
    opat(op,s)= foldl(kron, [i==s ? op : I2 for i in 1:L])
    sz=[opat(Z,s) for s in 1:L]; sx=[opat(X,s) for s in 1:L]
    HI = sum(J*sz[s]*sz[mod1(s+1,L)] for s in 1:L) + sum(h[s]*sz[s] for s in 1:L)
    HK = b*sum(sx)
    exp(-im*Matrix(HK)) * exp(-im*Matrix(HI))
end

function tr_uf_pow_tm(L, J, b, h, tmax)
    out = zeros(ComplexF64, tmax)
    for t in 1:tmax
        S,M = columns(t); κ=kappa_col(S,b); Bm=Bmat(S,J)
        acc = Matrix{ComplexF64}(I, 1<<t, 1<<t)
        for j in 1:L
            Aj = κ .* exp.(-im*h[j] .* M)
            acc = acc * (Aj .* Bm)                       # diag(Aj)·B
        end
        out[t] = tr(acc)
    end
    out
end

# ---- averaged doubled transfer matrix, dense on the V₀ (magnetization) block ----
function M_eigs_dense(t, J, b)
    S,M = columns(t); κ=kappa_col(S,b); Bm=Bmat(S,J); n=1<<t
    v0 = [(i,k) for i in 1:n for k in 1:n if M[i]==M[k]]
    d = length(v0)
    Mmat = Matrix{ComplexF64}(undef, d, d)
    @inbounds for p in 1:d
        (i,k) = v0[p]; a = κ[i]*conj(κ[k])
        for q in 1:d
            (ip,kp) = v0[q]
            Mmat[p,q] = a * Bm[i,ip]*conj(Bm[k,kp])       # diag(⟨𝔸⟩)·𝔹 within V₀
        end
    end
    eigvals(Mmat), d
end

# leg-wise (kernel-fused) application of a 2×2 gate to each of t qubits of the
# FIRST index of A (shape 2^t × m); B = g^{⊗t} applied without forming B.
function apply_legs!(A::Matrix{ComplexF64}, g, t)
    n,m = size(A); flat = reshape(A, n*m)
    for a in 0:t-1
        R = reshape(flat, 1<<a, 2, :)
        c0 = R[:,1,:]; c1 = R[:,2,:]                       # copies
        R[:,1,:] = g[1,1].*c0 .+ g[1,2].*c1
        R[:,2,:] = g[2,1].*c0 .+ g[2,2].*c1
    end
    reshape(flat, n, m)
end

# structured matvec 𝕄 v  (v length 4^t, index (i,k)):  D ⊙ (B·V·B†),  B=g^{⊗t}
# "legwise": kernel-fused O(t·4^t), single-thread, memory-lean (frontier lever).
# "dense": B·V·B† via BLAS zgemm, multi-threaded — faster on a many-core node
# for t≲14 (validated identical to legwise to 1e-15). Both never form 𝕄 (4^t×4^t).
function make_matvec(t, J, b; kind="dense")
    S,M = columns(t); κ=kappa_col(S,b); n=1<<t
    D = (κ .* conj.(transpose(κ))) .* (M .== transpose(M))
    if kind == "legwise"
        g = g2mat(J); gc = conj(g)
        mv = function(v)
            V = Matrix{ComplexF64}(reshape(copy(v), n, n))
            V = apply_legs!(V, g, t)                        # B on i-index
            Vt = Matrix{ComplexF64}(transpose(V))
            Vt = apply_legs!(Vt, gc, t)                     # B* on k-index
            vec(D .* transpose(Vt))
        end
        return mv, n
    end
    Bm = Bmat(S, J); Bh = adjoint(Bm)                       # dense-Bm (BLAS) path
    mv = v -> vec(D .* (Bm * reshape(v, n, n) * Bh))
    mv, n
end

function M_eigs_krylov(t, J, b; k=3t+12, kind="dense")
    mv, n = make_matvec(t, J, b; kind=kind)
    kd = 2k + 20
    v0 = rand(ComplexF64, n*n)
    vals, _, info = eigsolve(mv, v0, k, :LM; krylovdim=kd, maxiter=400, tol=1e-10)
    vals, info
end

# Block subspace iteration for the multiplicity m of eigenvalue 1 — the TL SFF.
# The unit eigenvalues of 𝕄 are all EXACTLY 1 (dense t≤8: K(t,L) flat in L), so
# the ramp is the multiplicity of one degenerate eigenvalue. Single-vector
# Krylov collapses degenerate copies (t=3: K=1.0 vs exact 5.0; t=8: 10.0004 vs
# exact dense 18.00044) — certifiable route is a BLOCK of width bsz > m:
# W ← 𝕄^s W with tall QR, Ritz values of H=W†(𝕄W), m = #{|λ−1| small}.
# Both gemms of the block application are batched: 𝕄V = D∘(B V B†) per column
# becomes (B·[V₁…V_p]) then ([Y₁;…;Y_p]·B†) — two large zgemms + permutes.
function make_blockapply(t, J, b)
    S,Mg = columns(t); κ=kappa_col(S,b); n=1<<t
    D  = (κ .* conj.(transpose(κ))) .* (Mg .== transpose(Mg))
    Bm = Bmat(S,J); Bh = adjoint(Bm); Dv = vec(D)
    function bapp(W)
        p  = size(W,2)
        BV = Bm * reshape(W, n, n*p)                                   # gemm 1
        Z  = reshape(permutedims(reshape(BV, n, n, p), (1,3,2)), n*p, n)
        ZB = Z * Bh                                                    # gemm 2
        reshape(permutedims(reshape(ZB, n, p, n), (1,3,2)), n*n, p) .* Dv
    end
    bapp, n
end

function M_ritz_block(t, J, b; bsz=2t+6, s=6, outers=12)
    bapp, n = make_blockapply(t, J, b)
    W = Matrix(qr!(randn(ComplexF64, n*n, bsz)).Q)
    ritz = ComplexF64[]; m = -1; Kest = NaN; rnorm = NaN; conv = false
    for it in 1:outers
        for _ in 1:s; W = Matrix(qr!(bapp(W)).Q); end
        MW = bapp(W); H = W' * MW
        m0 = m; K0 = Kest
        F = eigen(H); ritz = F.values
        sel = findall(λ -> abs(λ-1) < 2e-2, ritz)
        m = length(sel)
        # residual certificate on the unit-Ritz cluster only: the extra
        # (bsz−m) columns chase the rotating sub-unit spectrum and never settle.
        Y = W * F.vectors[:, sel]
        rnorm = norm(MW * F.vectors[:, sel] - Y * Diagonal(ritz[sel])) / max(1.0, sqrt(m))
        Kest = real(sum(λ^128 for λ in ritz))
        @printf("    [block] t=%d it=%d m=%d K128=%.4f resid1=%.1e\n",
                t, it, m, Kest, rnorm); flush(stdout)
        if m == m0 && abs(Kest-K0) < 1e-3 && rnorm < 1e-6; conv = true; break; end
    end
    ritz, m, Kest, rnorm, conv
end

# K(t,L)=Tr[𝕄^L]=Σμ^L. From the top-k eigenvalues this is robust at large L:
# near-unit μ→~1, gapped μ→~0, so it recovers the ramp even if individual |μ|
# carry ~1e-4 Krylov error (unlike a hard |μ|=1 count). L≤128 ⇒ no overflow.
Ksum(evs, L) = real(sum(ComplexF64(μ)^L for μ in evs))
n_unit(evs; tol=1e-6) = count(μ -> abs(abs(μ)-1) < tol, evs)
bkp(t) = isodd(t) ? (t<=5 ? 2t-1 : 2t) : -1

function main()
    cfg = length(ARGS)>=1 ? JSON.parsefile(ARGS[1]) : Dict{String,Any}()
    mode   = get(cfg, "mode", "validate")
    tmax   = Int(get(cfg, "tmax", 7))
    tmin   = Int(get(cfg, "tmin", 1))         # skip t<tmin (rerun a single frontier t)
    tdense = Int(get(cfg, "tdense", tmax))
    Ls     = Int.(get(cfg, "Ls", [8,10,12,16,24,32,48,64,96,128]))
    mvkind = get(cfg, "matvec", "dense")      # "dense" (BLAS, ≤t14) | "legwise" (memory-lean)
    outp   = get(cfg, "out", "manifest.json")
    res = Dict{String,Any}("mode"=>mode, "J"=>J0, "b"=>B0, "tmax"=>tmax, "tmin"=>tmin,
                           "tdense"=>tdense, "Ls"=>Ls, "runs"=>[], "status"=>"ok")

    if mode == "validate"
        L=8; worst=0.0
        for r in 1:6
            h = (rand(L).*2 .- 1).*pi
            E  = exp.(im .* angle.(eigvals(uf_ed(L, J0, B0, h))))
            trED = [sum(E.^t) for t in 1:5]
            trTM = tr_uf_pow_tm(L, J0, B0, h, 5)
            e = maximum(abs.(trED .- trTM)); worst=max(worst,e)
            @printf("  bug-gate real %d: max|tr_ED - tr_TM| = %.2e\n", r, e); flush(stdout)
        end
        res["bug_gate_max_abs_err"] = worst
    end

    engine = get(cfg, "engine", "krylov")   # t>tdense engine; "block" overrides dense too
    tlist  = haskey(cfg, "ts") ? Int.(cfg["ts"]) : collect(max(tmin,1):tmax)
    res["engine"] = engine
    for t in tlist
        if engine == "block"
            t0=time(); ritz, m, Kest, rnorm, conv = M_ritz_block(t, J0, B0); dt=time()-t0
            push!(res["runs"], Dict("t"=>t, "method"=>"block", "bsz"=>2t+6,
                "ritz_mod"=>sort(abs.(ritz), rev=true), "m_unit"=>m, "K_TL"=>Float64(m),
                "K128_ritz"=>Kest, "resid"=>rnorm, "converged"=>conv,
                "bkp"=>bkp(t), "wall_s"=>dt))
            @printf("  [block]  t=%d m=%d K128=%.4f resid=%.1e conv=%s BKP=%d  (%.1fs)\n",
                    t, m, Kest, rnorm, string(conv), bkp(t), dt); flush(stdout)
        elseif t <= tdense
            evs, dim = M_eigs_dense(t, J0, B0)
            push!(res["runs"], Dict("t"=>t, "method"=>"dense-V0", "dim_V0"=>dim,
                "K_at_L"=>Dict(string(L)=>Ksum(evs,L) for L in Ls),
                "K_TL"=>Ksum(evs,128), "K_TL_nunit"=>n_unit(evs), "bkp"=>bkp(t)))
            @printf("  [dense]  t=%d dimV0=%d  K(L=8)=%.5f K(L=128)=%.5f nunit=%d  BKP=%d\n",
                    t, dim, Ksum(evs,8), Ksum(evs,128), n_unit(evs), bkp(t)); flush(stdout)
        else
            t0=time(); vals, info = M_eigs_krylov(t, J0, B0; kind=mvkind); dt=time()-t0
            push!(res["runs"], Dict("t"=>t, "method"=>"krylov-"*mvkind,
                "n_converged"=>info.converged, "k"=>3t+12,
                "K_at_L"=>Dict(string(L)=>Ksum(vals,L) for L in Ls if L>=32),
                "K_TL"=>Ksum(vals,128), "K_TL_nunit"=>n_unit(vals), "bkp"=>bkp(t),
                "wall_s"=>dt, "topmod"=>sort(abs.(vals), rev=true)[1:min(8,length(vals))]))
            @printf("  [krylov] t=%d conv=%d  K(L=64)=%.4f K(L=128)=%.4f  BKP=%d  (%.1fs)\n",
                    t, info.converged, Ksum(vals,64), Ksum(vals,128), bkp(t), dt); flush(stdout)
        end
        open(outp,"w") do io; JSON.print(io, res, 2) end
    end

    open(outp,"w") do io; JSON.print(io, res, 2) end
    println("WROTE ", outp); flush(stdout)
end

main()
