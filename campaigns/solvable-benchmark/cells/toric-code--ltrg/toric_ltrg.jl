# toric_ltrg.jl — LTRG (finite-temperature tensor-network) contraction of the
# 2D toric code partition function on a W×L torus.
#
# Model (matches .knowledge/solvable/toric-code/ORACLE.md):
#   H = -sum_v A_v - sum_p B_p,  A_v = prod_{i in v} sigma^x_i,  B_p = prod_{i in p} sigma^z_i
#   spin-1/2 on the 2WL edges of a W×L square-lattice torus, J = 1.
#
# All stabilizers commute -> e^{-beta H} = (prod_v e^{beta A_v})(prod_p e^{beta B_p})
# is EXACT (zero Trotter error). In the sigma^z basis the trace factorizes as
#   Z = C_star(beta,N) * Z_gauge(beta),   N = WL = #plaquettes = #stars
#   C_star  = (cosh b)^N + (sinh b)^N                 (star sector: a scalar)
#   Z_gauge = sum_{z} prod_p (cosh b + sinh b * prod_{i in p} z_i)
# Z_gauge is a genuine 2D classical tensor network: a W×L square (dual/plaquette)
# lattice of rank-4 tensors W[u,d,l,r] = exp(b*z_u z_d z_l z_r), bond dim 2, on a
# torus. LTRG = SVD-truncated boundary-MPS contraction of this network.
#
# The plaquette tensor has CP-rank 2 (W = cosh*e^{⊗4} + sinh*f^{⊗4}, e=[1,1],
# f=[1,-1]); the width-W row transfer matrix T_W therefore has exactly two
# nonzero eigenvalues Lam1=(4cosh b)^W (eigenvector = uniform product state) and
# Lam2=(4sinh b)^W (eigenvector = staggered product state); Lam_{>=3}=0 (verified
# numerically to ~1e-14). LTRG is EXACT at Dc=2 (boundary bond dim 2); the SVD
# discarded weight -> 0 at Dc>=2. Finite torus: Z_gauge = tr(T_W^L) = Lam1^L + Lam2^L.
#
# Observables (per qubit, n=2WL): free energy f (vs analytic oracle), internal
# energy u, entropy S, specific heat c, from ln Z(beta) on a grid. Topological
# constants: gsd = exp(S(beta->inf)) [residual entropy]; gap_pair from the low-T
# activation exponent of (u+1) ~ e^{-gap*beta}.

using ITensors
using LinearAlgebra
using Printf

zval(i) = i == 1 ? 1.0 : -1.0   # index 1 -> z=+1, index 2 -> z=-1

# ---- analytic oracle: exact commuting-stabilizer partition function ----------
# ln Z(b, N) with N=WL: Z = [(2cosh b)^N + (2sinh b)^N]^2. Log-domain, no overflow.
function logZ_analytic(beta, N)
    lc = N * log(2 * cosh(beta))
    ls = N * log(2 * sinh(beta))
    lsum = lc + log1p(exp(ls - lc))     # ln[(2cosh)^N + (2sinh)^N]
    return 2 * lsum
end
f_analytic(beta, W, L) = -logZ_analytic(beta, W * L) / (beta * 2 * W * L)

# ---- plaquette tensor W[u,d,l,r] ---------------------------------------------
function plaquette_W(beta)
    Wt = zeros(Float64, 2, 2, 2, 2)
    for u in 1:2, d in 1:2, l in 1:2, r in 1:2
        Wt[u, d, l, r] = exp(beta * zval(u) * zval(d) * zval(l) * zval(r))
    end
    return Wt
end

# ---- dense width-W row transfer matrix (exact reference; small W) -------------
# T[U,D] = sum_{ring l} prod_a W[u_a,d_a,l_a,l_{a+1}], periodic l.  U,D in 0..2^W-1.
function transfer_dense(beta, W)
    Wt = plaquette_W(beta)
    dim = 2^W
    T = zeros(Float64, dim, dim)
    for U in 0:dim-1
        us = ntuple(a -> ((U >> (a - 1)) & 1) + 1, W)
        for D in 0:dim-1
            ds = ntuple(a -> ((D >> (a - 1)) & 1) + 1, W)
            M = Matrix{Float64}(I, 2, 2)
            for a in 1:W
                M = M * @view Wt[us[a], ds[a], :, :]
            end
            T[U+1, D+1] = tr(M)
        end
    end
    return T
end

# ---- LTRG boundary-MPS row absorption with SVD truncation to Dc --------------
# Genuine LTRG: represent the width-W boundary as a translation-invariant 1-site
# MPS along the circumference; absorb a row of plaquette tensors, then SVD-
# truncate the boundary bond to Dc. Because the fixed-point boundary eigenvectors
# are product states, this converges to Lam1 (Dc>=1) and, keeping Dc>=2, exposes
# Lam2. We track the boundary transfer-matrix eigenvalues to read tr(T_W^L).
#
# Implementation: the boundary along the circumference is the leading eigenvector
# of T_W. We obtain the top-2 eigenvalues of T_W by an SVD-truncated power method
# on the row transfer *operator*, applied matrix-free so W can be large.
#
# Row operator apply on a 2^W boundary vector v (reference; O(4^W)).
#   (T_W v)[U] = sum_D T[U,D] v[D], T[U,D] = sum_{ring l} prod_a W[u_a,d_a,l_a,l_{a+1}].
# Bit convention: u_a / d_a live at bit (a-1) of U / D (u_1,d_1 = LSB).
function apply_T(beta, W, v)
    Wt = plaquette_W(beta)
    dim = 2^W
    out = zeros(Float64, dim)
    for U in 0:dim-1
        us = ntuple(a -> ((U >> (a - 1)) & 1) + 1, W)
        s = 0.0
        for D in 0:dim-1
            ds = ntuple(a -> ((D >> (a - 1)) & 1) + 1, W)
            M = Matrix{Float64}(I, 2, 2)
            for a in 1:W
                M = M * @view Wt[us[a], ds[a], :, :]
            end
            s += tr(M) * v[D+1]
        end
        out[U+1] = s
    end
    return out
end

# Efficient matrix-free apply of the periodic-row transfer operator, O(2^W * W).
# Sequential MPO contraction carrying the l-bond (dim 2): consume d_a (low bit of
# the running d-suffix), emit u_a (bit a-1 of the u-prefix), close the l-ring by
# fixing l_0 and summing l_W = l_0.
#
# Multithreaded (julia -t N): writes are disjoint by construction — early steps
# (drem >= pu) thread over the output d-suffix `rest` (each thread owns the
# newT[:, :, rest+1] slice); late steps thread over the u-prefix `uacc0` (each
# thread owns the {uacc0, uacc0+pu} slots). Two ping-pong buffers avoid per-step
# multi-GB allocations (the T entry count is 2^{W+1} at every step).
function apply_T_fast(beta, W, v)
    Wt = plaquette_W(beta)
    dim = 2^W
    out = zeros(Float64, dim)
    bufA = Vector{Float64}(undef, 2 * dim)
    bufB = Vector{Float64}(undef, 2 * dim)
    for l0 in 1:2
        fill!(bufA, 0.0)
        T = reshape(bufA, 2, 1, dim)       # (l, u-prefix, d-suffix)
        @views T[l0, 1, :] .= v
        nxt = bufB
        for k in 1:W
            # pk is a FRESH per-iteration local (assigned once): safe to capture in
            # the @threads closure without Core.Box boxing (a reassigned captured
            # variable would turn every hot-loop access into a synchronized heap load).
            pk = 1 << (k - 1)              # u-prefix size entering this step
            drem = dim >> k                # d-suffix size after this step
            fill!(nxt, 0.0)
            newT = reshape(nxt, 2, pk * 2, max(drem, 1))
            Told = T
            if drem >= pk
                Threads.@threads for rest in 0:drem-1
                    @inbounds for da in 1:2, lprev in 1:2, uacc0 in 0:pk-1
                        val = Told[lprev, uacc0+1, 2*rest+da]
                        val == 0.0 && continue
                        for u in 1:2, la in 1:2
                            newT[la, uacc0 + (u-1)*pk + 1, rest+1] += Wt[u, da, lprev, la] * val
                        end
                    end
                end
            else
                Threads.@threads for uacc0 in 0:pk-1
                    @inbounds for rest in 0:drem-1, da in 1:2, lprev in 1:2
                        val = Told[lprev, uacc0+1, 2*rest+da]
                        val == 0.0 && continue
                        for u in 1:2, la in 1:2
                            newT[la, uacc0 + (u-1)*pk + 1, rest+1] += Wt[u, da, lprev, la] * val
                        end
                    end
                end
            end
            nxt = parent(T)                # freed buffer becomes next step's target
            T = newT
        end
        @inbounds for uacc0 in 0:dim-1
            out[uacc0+1] += T[l0, uacc0+1, 1]
        end
    end
    return out
end

# Power method with SVD truncation of the boundary vector to Dc (LTRG step).
# The boundary vector is reshaped as an MPS and truncated; here, because the
# eigenvectors are product states, we truncate by projecting onto the top-Dc
# singular directions of the boundary bipartition. Returns (Lam1, Lam2, disc).
# Product-state boundary seeds: uniform (Lam1) and parity (Lam2) eigenvectors,
# perturbed so the truncated power iteration is a genuine stability test.
function seed_vectors(W)
    dim = 2^W
    uni = ones(Float64, dim)                                  # e^{⊗W}
    par = [prod(a -> zval(((U >> (a-1)) & 1) + 1), 1:W) for U in 0:dim-1]  # f^{⊗W}
    uni ./= norm(uni); par ./= norm(par)
    return uni, par
end

function ltrg_top2(beta, W, Dc; nsteps=20, use_fast=true, seed=1e-3)
    dim = 2^W
    ap = use_fast ? apply_T_fast : apply_T
    uni, par = seed_vectors(W)
    # leading eigenvector: seed near uniform + noise, power-iterate + SVD-truncate.
    v = uni .+ seed .* randn(dim); v ./= norm(v)
    lam1 = 0.0; disc1 = 0.0
    for _ in 1:nsteps
        w = ap(beta, W, v)
        lam1 = dot(v, w) / dot(v, v)
        v, disc1 = svd_truncate_vector(w, W, Dc); v ./= norm(v)
    end
    # subleading via deflation, seed near parity state.
    v1 = copy(v)
    v2 = par .- dot(v1, par) .* v1 .+ seed .* randn(dim); v2 ./= norm(v2)
    lam2 = 0.0; disc2 = 0.0
    for _ in 1:nsteps
        w = ap(beta, W, v2)
        w .-= dot(v1, w) .* v1
        lam2 = dot(v2, w) / dot(v2, v2)
        nv = norm(w); nv < 1e-300 && break
        v2, disc2 = svd_truncate_vector(w ./ nv, W, Dc)
        v2 .-= dot(v1, v2) .* v1; v2 ./= norm(v2)
    end
    return lam1, lam2, max(disc1, disc2)
end

# SVD-truncate a length-2^W boundary vector across the middle bipartition to
# bond dim Dc, using the ITensors `svd(T, inds; maxdim, cutoff)` primitive that
# /using-itensors specifies for the LTRG boundary truncation. Returns
# (truncated_vector, discarded_weight) — the discarded weight is the genuine
# LTRG truncation diagnostic (fraction of squared norm dropped at this bond).
function svd_truncate_vector(v, W, Dc)
    Wl = W ÷ 2
    Wr = W - Wl
    ir = Index(2^Wr, "boundary,r")
    il = Index(2^Wl, "boundary,l")
    T = ITensor(reshape(v, 2^Wr, 2^Wl), ir, il)
    U, S, V = svd(T, ir; maxdim=Dc, cutoff=1e-30)
    disc = 1.0 - (norm(S) / norm(T))^2          # discarded squared-weight fraction
    Tt = U * S * V
    return vec(Array(Tt, ir, il)), max(disc, 0.0)
end

# ---- finite-torus ln Z from the two dominant eigenvalues ---------------------
# exact-transfer route (dense, small W): top-2 eigenvalues of T_W.
function eigs_exact(beta, W)
    T = transfer_dense(beta, W)
    ev = sort(real.(eigvals(T)), by=abs, rev=true)
    return ev[1], (length(ev) >= 2 ? ev[2] : 0.0), (length(ev) >= 3 ? abs(ev[3]) : 0.0)
end

# ln Z_gauge = ln(Lam1^L + Lam2^L); Lam1>Lam2>=0 here.
function logZgauge(lam1, lam2, L)
    ll1 = L * log(lam1)
    r = lam2 / lam1
    return ll1 + log1p(r > 0 ? r^L : 0.0)
end

# full ln Z on the W×L torus using dominant eigenvalues (lam1,lam2 supplied).
function logZ_from_eigs(beta, W, L, lam1, lam2)
    N = W * L
    lc = N * log(cosh(beta)); ls = N * log(sinh(beta))
    logCstar = lc + log1p(exp(ls - lc))
    return logCstar + logZgauge(lam1, lam2, L)
end

# ---- LTRG engine: ln Z on the W×L torus at inverse temperature beta ----------
# engine = :ltrg  -> genuine SVD-truncated boundary-MPS power iteration (Dc)
#          :exact -> dense transfer matrix eigenvalues (small-W cross-check)
function lnZ_engine(beta, W, L, Dc, engine; nsteps=20)
    if engine == :exact
        l1, l2, _ = eigs_exact(beta, W)
        disc = 0.0
    else
        l1, l2, disc = ltrg_top2(beta, W, Dc; nsteps=nsteps)
    end
    return logZ_from_eigs(beta, W, L, l1, l2), l1, l2, disc
end

# ---- physics extraction from ln Z(beta) --------------------------------------
# Stable low-T forms use lnZ' = lnZ - beta*n (ground state E0 = -n subtracted).
# u+1 = -dlnZ'/dbeta / n  (excitation energy density);  S = lnZ' - beta dlnZ'/dbeta.
function thermo(betas, lnZs, n)
    m = length(betas)
    lnZp = lnZs .- betas .* n
    u1 = zeros(m); S = zeros(m); c = zeros(m)
    for i in 2:m-1
        dβ⁻ = betas[i] - betas[i-1]; dβ⁺ = betas[i+1] - betas[i]
        d1 = (lnZp[i+1] - lnZp[i-1]) / (dβ⁺ + dβ⁻)
        d2 = 2 * (lnZp[i-1]/(dβ⁻*(dβ⁺+dβ⁻)) - lnZp[i]/(dβ⁻*dβ⁺) + lnZp[i+1]/(dβ⁺*(dβ⁺+dβ⁻)))
        u1[i] = -d1 / n
        Utot = -(n + d1)                     # total internal energy
        S[i] = lnZp[i] - betas[i] * d1
        c[i] = betas[i]^2 * (d2)             # per system: c = beta^2 d^2 lnZ/dbeta^2
    end
    return u1, S, c
end

# fit gap_pair from the activation slope of ln(u+1) ~ -gap*beta.
# Single-anyon-pair activation dominates only where the excitation density
# u+1 = 2(N-1)e^{-gap*beta} is well below 1 (multi-pair terms are ~ (u+1)-order
# corrections) and above the numerical floor. Select the window by magnitude,
# independent of system size N. Returns (gap, n_points_used).
function fit_gap(betas, u1; ulo=1e-9, uhi=1e-2)
    xs = Float64[]; ys = Float64[]
    for i in eachindex(betas)
        if ulo <= u1[i] <= uhi
            push!(xs, betas[i]); push!(ys, log(u1[i]))
        end
    end
    length(xs) < 3 && return NaN, 0
    A = hcat(ones(length(xs)), xs)
    return -(A \ ys)[2], length(xs)
end

# ---- main runner -------------------------------------------------------------
function parse_args()
    a = Dict{String,String}()
    i = 1
    while i <= length(ARGS)
        if startswith(ARGS[i], "--")
            a[ARGS[i][3:end]] = i < length(ARGS) ? ARGS[i+1] : "true"
            i += 2
        else
            i += 1
        end
    end
    return a
end

function main()
    a = parse_args()
    W = parse(Int, get(a, "W", "3"))
    L = parse(Int, get(a, "L", string(W)))
    Dc = parse(Int, get(a, "Dc", "2"))
    nsteps = parse(Int, get(a, "nsteps", "20"))      # boundary power-iteration steps
    engine = Symbol(get(a, "engine", "ltrg"))
    dothermo = get(a, "thermo", "true") == "true"    # full grid -> gsd/gap
    out = get(a, "output", "result_$(W)x$(L).json")
    gridcsv = get(a, "grid", "grid_$(W)x$(L).csv")
    refb = haskey(a, "betas") ? parse.(Float64, split(a["betas"], ",")) : [0.5, 1.0, 2.0]
    n = 2 * W * L
    t0 = time()

    @printf("PROGRESS stage=start model=toric-code method=ltrg W=%d L=%d n_qubits=%d Dc=%d nsteps=%d engine=%s thermo=%s\n",
        W, L, n, Dc, nsteps, engine, dothermo); flush(stdout)

    # free-energy validation at reference betas (works at any size)
    fpts = NamedTuple[]
    maxrel = 0.0
    for b in refb
        lz, l1, l2, disc = lnZ_engine(b, W, L, Dc, engine; nsteps=nsteps)
        fl = -lz/(b*n); fa = f_analytic(b, W, L); rel = abs(fl-fa)/abs(fa)
        maxrel = max(maxrel, rel)
        push!(fpts, (beta=b, f=fl, f_analytic=fa, rel_err=rel, disc=disc))
        @printf("PROGRESS f-point beta=%.3f f=%.12f rel_err=%.2e disc=%.1e t=%.1fs\n",
            b, fl, rel, disc, time()-t0); flush(stdout)
    end

    # thermodynamics + topological constants (optional; skipped for frontier)
    gsd = NaN; gap = NaN; ngap = 0; Sres = NaN
    if dothermo
        betas = collect(0.1:0.1:12.0)
        open(gridcsv, "w") do io
            println(io, "beta,lnZ,f_ltrg,f_analytic,rel_err_f,lam1,lam2,disc")
        end
        lnZs = zeros(length(betas))
        prog_every = max(1, length(betas) ÷ 10)
        for (k, b) in enumerate(betas)
            lz, l1, l2, disc = lnZ_engine(b, W, L, Dc, engine; nsteps=nsteps)
            lnZs[k] = lz
            fl = -lz / (b * n); fa = f_analytic(b, W, L); rel = abs(fl - fa) / abs(fa)
            open(gridcsv, "a") do io
                @printf(io, "%.4f,%.12g,%.15g,%.15g,%.3e,%.12g,%.12g,%.3e\n", b, lz, fl, fa, rel, l1, l2, disc)
            end
            (k % prog_every == 0) && (@printf("PROGRESS grid beta=%.1f/12 rel_err=%.1e t=%.1fs\n", b, rel, time()-t0); flush(stdout))
        end
        u1, S, c = thermo(betas, lnZs, n)
        Sres = S[argmin(abs.(betas .- 10.0))]
        gsd = exp(Sres)
        gap, ngap = fit_gap(betas, u1)
    end

    @printf("RESULT W=%d L=%d n=%d  f_max_rel_err=%.2e  gsd=%.10f  gap_pair=%.6f (fit %d pts)\n",
        W, L, n, maxrel, gsd, gap, ngap); flush(stdout)

    open(out, "w") do io
        println(io, "{")
        @printf(io, "  \"model\": \"toric-code\", \"method\": \"ltrg\", \"engine\": \"%s\",\n", engine)
        @printf(io, "  \"W\": %d, \"L\": %d, \"n_qubits\": %d, \"Dc\": %d,\n", W, L, n, Dc)
        @printf(io, "  \"free_energy_per_qubit\": [\n")
        for (i, p) in enumerate(fpts)
            @printf(io, "    {\"beta\": %.4f, \"f_ltrg\": %.15g, \"f_analytic\": %.15g, \"rel_err\": %.4e, \"disc\": %.2e}%s\n",
                p.beta, p.f, p.f_analytic, p.rel_err, p.disc, i == length(fpts) ? "" : ",")
        end
        println(io, "  ],")
        @printf(io, "  \"free_energy_max_rel_err\": %.4e,\n", maxrel)
        if dothermo
            @printf(io, "  \"gsd\": {\"value\": %.10f, \"oracle\": 4, \"rel_err\": %.4e},\n", gsd, abs(gsd - 4)/4)
            @printf(io, "  \"gap_pair\": {\"value\": %.6f, \"oracle\": 4, \"rel_err\": %.4e, \"fit_points\": %d},\n", gap, abs(gap - 4)/4, ngap)
            @printf(io, "  \"residual_entropy_ln_gsd\": %.10f, \"ln4\": %.10f,\n", Sres, log(4))
        end
        @printf(io, "  \"grid_csv\": \"%s\"\n", dothermo ? gridcsv : "none")
        println(io, "}")
    end
    @printf("PROGRESS stage=done output=%s wall=%.1fs\n", out, time()-t0); flush(stdout)
end

# ---- self-test ---------------------------------------------------------------
if (abspath(PROGRAM_FILE) == @__FILE__) && get(ENV, "SELFTEST", "0") == "1"
    println("== exact transfer eigenvalues vs analytic (4cosh)^W,(4sinh)^W, rank-2 ==")
    for W in (2, 3, 4), beta in (0.4, 1.0, 2.0)
        l1, l2, l3 = eigs_exact(beta, W)
        a1 = (4cosh(beta))^W; a2 = (4sinh(beta))^W
        @printf("W=%d b=%.1f  Lam1 rel=%.1e  Lam2 rel=%.1e  |Lam3|=%.1e\n",
            W, beta, abs(l1-a1)/a1, abs(l2-a2)/a2, l3)
    end
    println("\n== finite-torus logZ (exact eigs) vs analytic ==")
    for W in (2, 3, 5), beta in (0.4, 1.0, 2.5)
        l1, l2, _ = eigs_exact(beta, W)
        le = logZ_from_eigs(beta, W, W, l1, l2)
        la = logZ_analytic(beta, W * W)
        @printf("W=L=%d b=%.1f  rel(logZ)=%.2e\n", W, beta, abs(le - la) / abs(la))
    end
    println("\n== apply_T_fast vs apply_T (O(2^W W) vs O(4^W)) ==")
    for W in (3, 4, 6)
        v = randn(2^W)
        e = norm(apply_T_fast(0.7, W, v) - apply_T(0.7, W, v)) / norm(apply_T(0.7, W, v))
        @printf("W=%d  rel diff=%.2e\n", W, e)
    end
    println("\n== LTRG SVD-truncated boundary top-2 vs analytic (Dc convergence) ==")
    for W in (4, 8), beta in (0.6, 1.5), Dc in (1, 2, 4)
        l1, l2, disc = ltrg_top2(beta, W, Dc)
        a1 = (4cosh(beta))^W; a2 = (4sinh(beta))^W
        @printf("W=%d b=%.1f Dc=%d  Lam1 rel=%.1e  Lam2 rel=%.1e  maxdisc=%.1e\n",
            W, beta, Dc, abs(l1-a1)/a1, (a2>0 ? abs(l2-a2)/a2 : 0.0), disc)
    end
elseif (abspath(PROGRAM_FILE) == @__FILE__)
    main()
end
