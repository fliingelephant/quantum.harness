# aklt_mps.jl — AKLT spin-1 chain via MPSKit (method-mps / using-mpskit route)
#
# H = sum_i [ S_i.S_{i+1} + (1/3)(S_i.S_{i+1})^2 ],  spin-1 (d=3).   (oracle convention)
#
# Physics: the ground state is the EXACT bond-dimension-2 valence-bond-solid MPS.
# Bond dimension D is therefore a COST knob, not an accuracy knob (cf. toric-peps
# cell). The honest "largest size" is the THERMODYNAMIC LIMIT (L=infinity), reached
# directly by VUMPS on a 1-site uniform cell at D=2. A finite-L DMRG ladder shows the
# finite axis is unbounded (E/(L-1) = -2/3 exactly at every L).
#
# Oracle anchors reproduced (infinite chain, from the 2x2 transfer matrix):
#   e0_per_site = -2/3,   <Sz_0 Sz_r> = (4/3)(-1/3)^r  (r1=-4/9, r2=4/27),
#   string_order O^z = -4/9,   correlation length xi = 1/ln3 ~ 0.910.
#
# Env-driven:  D_LIST (space-sep VUMPS bond dims), L_LIST (finite DMRG lengths),
#              FIN_D (finite DMRG bond dim), OUT_JSON, BLAS_THREADS, TOL, MAXITER.

using MPSKit, MPSKitModels, TensorKit, LinearAlgebra, Printf
using MPSKit: calc_galerkin

BLAS.set_num_threads(parse(Int, get(ENV, "BLAS_THREADS", "4")))
log(msg) = (println(msg); flush(stdout))

const TOL     = parse(Float64, get(ENV, "TOL", "1e-12"))
const MAXITER = parse(Int,     get(ENV, "MAXITER", "200"))

# ---- spin-1 local operators (MPSKitModels; internally-consistent basis) -------
const Sx = S_x(ComplexF64, Trivial; spin=1)
const Sy = S_y(ComplexF64, Trivial; spin=1)
const Sz = S_z(ComplexF64, Trivial; spin=1)
const Vphys  = space(Sz, 1)                       # physical spin-1 space (C^3)
const SZDIAG = real(diag(convert(Array, Sz)))     # Sz eigenvalues in basis order

# ---- two-site bond operator  h = S.S + (1/3)(S.S)^2 ---------------------------
const SS    = Sx ⊗ Sx + Sy ⊗ Sy + Sz ⊗ Sz
const HBOND = SS + (1/3) * (SS * SS)

build_H_inf() = InfiniteMPOHamiltonian(PeriodicVector([Vphys]), (1, 2) => HBOND)
build_H_fin(L) = FiniteMPOHamiltonian(fill(Vphys, L), (i, i+1) => HBOND for i in 1:L-1)

# Exact oracle values (closed form) --------------------------------------------
const E0_SITE   = -2/3
szsz_exact(r)   = (4/3) * (-1/3)^r
const STRING_EX = -4/9

# ---- transfer-matrix correlators from the converged uniform tensor -----------
# Replicates the oracle math exactly: build D^2 x D^2 transfer matrices from the
# left-canonical tensor A, contract with leading left/right eigenvectors.
function tm_observables(psi)
    A  = convert(Array, psi.AL[1])           # (Dl, d, Dr)
    d  = size(A, 2)
    As = [A[:, s, :] for s in 1:d]
    T   = sum(kron(As[s], conj(As[s]))                       for s in 1:d)
    Tsz = sum(SZDIAG[s]           * kron(As[s], conj(As[s])) for s in 1:d)
    Tu  = sum(cis(pi*SZDIAG[s])   * kron(As[s], conj(As[s])) for s in 1:d)   # exp(i*pi*Sz)
    Fr = eigen(T);            ir = argmax(real.(Fr.values)); rv = Fr.vectors[:, ir]
    Fl = eigen(permutedims(T)); il = argmax(real.(Fl.values)); lv = Fl.vectors[:, il]
    lead = maximum(real.(Fr.values))
    nrm  = sum(lv .* rv)                                      # lv @ rv  (no conjugation)
    szsz(r)  = real((transpose(lv) * Tsz * (T^(r-1))  * Tsz * rv) / nrm)
    strord(D) = real((transpose(lv) * Tsz * (Tu^(D-1)) * Tsz * rv) / nrm)
    return (lead=lead, szsz1=szsz(1), szsz2=szsz(2), string=strord(32))
end

schmidt(psi_C) = sort(svdvals(convert(Array, psi_C)); rev=true)

# ---- VUMPS at bond dimension D (infinite / thermodynamic limit) --------------
function run_vumps(D)
    log("[VUMPS] D=$D  start")
    H    = build_H_inf()
    psi0 = InfiniteMPS([Vphys], [ComplexSpace(D)])
    t0 = time()
    psi, envs, delta = find_groundstate(psi0, H, VUMPS(; tol=TOL, maxiter=MAXITER, verbosity=1))
    wall = time() - t0
    e     = real(expectation_value(psi, H)) / length(psi)
    bnorm = sqrt(sum(abs2(calc_galerkin(pos, psi, H, psi, envs)) for pos in 1:length(psi)) / length(psi))
    xi    = try correlation_length(psi) catch; NaN end
    schm  = schmidt(psi.C[1])
    tm    = tm_observables(psi)
    log(@sprintf("[VUMPS] D=%d  e0/site=%.15f (exact -2/3, rel_err=%.2e)  ||B||=%.2e  xi=%.4f  wall=%.1fs",
                 D, e, abs(e-E0_SITE)/abs(E0_SITE), bnorm, xi, wall))
    log(@sprintf("[VUMPS] D=%d  szsz1=%.15f (exact -4/9)  szsz2=%.15f (exact 4/27)  string=%.15f (exact -4/9)  lead_eval=%.12f",
                 D, tm.szsz1, tm.szsz2, tm.string, tm.lead))
    log("[VUMPS] D=$D  Schmidt(top6)=" * join((@sprintf("%.3e", x) for x in schm[1:min(6,end)]), ", "))
    return (D=D, e=e, bnorm=bnorm, xi=xi, wall=wall, schm=schm, tm=tm)
end

# ---- finite DMRG at length L, open boundary ----------------------------------
function run_dmrg(L, D)
    log("[DMRG] L=$L D=$D  start")
    H    = build_H_fin(L)
    psi0 = FiniteMPS(L, Vphys, ComplexSpace(D))
    t0 = time()
    psi, envs, delta = find_groundstate(psi0, H, DMRG(; tol=max(TOL,1e-11), maxiter=MAXITER, verbosity=1))
    wall = time() - t0
    E      = real(expectation_value(psi, H))
    Eexact = -2*(L-1)/3                          # OBC: L-1 bonds
    schm   = schmidt(psi.C[div(L,2)])
    relerr = abs(E-Eexact)/abs(Eexact)
    log(@sprintf("[DMRG] L=%d D=%d  E=%.12f  exact=%.12f  E/(L-1)=%.15f  rel_err=%.2e  wall=%.1fs",
                 L, D, E, Eexact, E/(L-1), relerr, wall))
    log("[DMRG] L=$L  mid-bond Schmidt(top4)=" * join((@sprintf("%.3e", x) for x in schm[1:min(4,end)]), ", "))
    return (L=L, D=D, E=E, Eexact=Eexact, relerr=relerr, wall=wall, schm=schm)
end

# ---- minimal JSON writer (no extra deps) -------------------------------------
jval(x::AbstractString) = "\"$x\""
jval(x::Bool)           = string(x)
jval(x::Real)           = (isnan(x) || isinf(x)) ? "null" : string(x)
jrec(p) = "{" * join(("\"$k\": $(jval(v))" for (k,v) in p), ", ") * "}"
function write_json(path, records)
    open(path, "w") do io
        println(io, "[")
        for (k, r) in enumerate(records)
            println(io, "  " * jrec(r) * (k < length(records) ? "," : ""))
        end
        println(io, "]")
    end
    log("[json] wrote $(length(records)) records -> $path")
end

# ---- main --------------------------------------------------------------------
function main()
    dlist = parse.(Int, split(get(ENV, "D_LIST", "2")))
    llist = [x for x in parse.(Int, split(get(ENV, "L_LIST", ""))) if x > 0]
    find  = parse(Int, get(ENV, "FIN_D", "8"))
    out   = get(ENV, "OUT_JSON", "aklt_mps_result.json")
    log("== AKLT/MPS ==  D_LIST=$dlist  L_LIST=$llist  FIN_D=$find  BLAS=$(BLAS.get_num_threads())")

    recs = Vector{Vector{Pair{String,Any}}}()

    for D in dlist
        try
            r = run_vumps(D)
            size_label = "thermodynamic-limit uniform MPS (VUMPS), D=$D"
            push!(recs, ["regime"=>"infinite", "size"=>size_label, "D"=>D, "observable"=>"e0_per_site",
                         "value"=>r.e, "oracle"=>E0_SITE, "rel_err"=>abs(r.e-E0_SITE)/abs(E0_SITE),
                         "bnorm"=>r.bnorm, "xi"=>r.xi, "n_schmidt_gt_1e-8"=>count(>(1e-8), r.schm), "wall_s"=>r.wall])
            # full observable set from the exact D=2 anchor (all machine-exact there)
            if D == 2 || D == first(dlist)
                push!(recs, ["regime"=>"infinite", "size"=>size_label, "D"=>D, "observable"=>"szsz_r1",
                             "value"=>r.tm.szsz1, "oracle"=>szsz_exact(1), "rel_err"=>abs(r.tm.szsz1-szsz_exact(1))/abs(szsz_exact(1)), "wall_s"=>r.wall])
                push!(recs, ["regime"=>"infinite", "size"=>size_label, "D"=>D, "observable"=>"szsz_r2",
                             "value"=>r.tm.szsz2, "oracle"=>szsz_exact(2), "rel_err"=>abs(r.tm.szsz2-szsz_exact(2))/abs(szsz_exact(2)), "wall_s"=>r.wall])
                push!(recs, ["regime"=>"infinite", "size"=>size_label, "D"=>D, "observable"=>"string_order",
                             "value"=>r.tm.string, "oracle"=>STRING_EX, "rel_err"=>abs(r.tm.string-STRING_EX)/abs(STRING_EX), "wall_s"=>r.wall])
            end
        catch e
            log("[VUMPS] D=$D  FAILED: $(sprint(showerror, e))")
        end
        write_json(out, recs)                    # incremental: survive a later crash
    end

    for L in llist
        try
            r = run_dmrg(L, find)
            push!(recs, ["regime"=>"finite-OBC", "size"=>"finite chain L=$L (OBC), D=$find", "L"=>L, "D"=>find,
                         "observable"=>"e0_total", "value"=>r.E, "oracle"=>r.Eexact, "rel_err"=>r.relerr,
                         "n_schmidt_gt_1e-8"=>count(>(1e-8), r.schm), "wall_s"=>r.wall])
        catch e
            log("[DMRG] L=$L  FAILED: $(sprint(showerror, e))")
        end
        write_json(out, recs)
    end

    log("== DONE ==")
end

main()
