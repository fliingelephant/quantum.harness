using ITensors
using LinearAlgebra
using Printf

# ---------------------------------------------------------------------------
# LTRG for the spin-1 AKLT chain.
#
#   H = sum_bond [ S_i . S_{i+1} + (1/3)(S_i . S_{i+1})^2 ]   (PBC, J=1)
#
# Baseline single-layer linear-cooling LTRG (Li et al., PRL 2011): map the
# quantum chain at finite T to a (1+1)D classical tensor network by symmetric
# Trotter-Suzuki, cool the infinite-chain thermal operator rho ~ e^{-beta H}
# with an iTEBD-style 2-site unit cell, SVD-truncate the operator-space bond to
# Dc. The spatial trace over L sites is a binary-exponentiated transfer matrix,
# so u(beta) and f(beta) are L-independent for large L (thermodynamic limit);
# finite L recovers the L-site PBC ring exactly (up to Trotter + Dc).
#
# AKLT is GAPPED (Delta ~ 0.70 in this convention) with an exact bond-dimension-2
# MPS ground state, so:
#   * u(beta) - e0 ~ e^{-beta Delta}  (exponential, not the T^2 law of a critical
#     chain): beta ~ 30-40 already saturates e0 to the Trotter/truncation floor;
#   * the thermal MPO -> |GS><GS| (operator rank chi^2 = 4) as beta -> inf, so the
#     kept bond chi SHRINKS toward ~4 at low T -- no truncation-drift wall.
#
# Physics core (supergate / absorb_layer / scaled_power / impurity_expectation)
# mirrors the validated hubbard-1d-lieb-wu--ltrg driver; here the local space is
# q=3 spin-1 (no fermion signs) and the 2-site gate is exp(-delta h) of the plain
# AKLT bond matrix.  Observables: energy per site (-> -2/3) and the
# nearest-neighbour <S^z_i S^z_{i+1}> (-> -4/9).
# ---------------------------------------------------------------------------

args = Dict{String, String}()
for i in 1:2:length(ARGS)
    args[ARGS[i]] = ARGS[i + 1]
end

Ls = parse.(Int, split(args["--Ls"], ","))
checkpoints = sort(parse.(Float64, split(args["--betas"], ",")))
beta_max = maximum(checkpoints)
taus = parse.(Float64, split(args["--taus"], ","))
dcs = parse.(Int, split(args["--dcs"], ","))
cutoff = parse(Float64, get(args, "--cutoff", "1e-12"))
output_path = args["--output"]
grid_path = args["--grid"]

all(iseven, Ls) || error("baseline two-site-unit-cell LTRG requires even L")
for tau in taus, cp in checkpoints
    isapprox(cp / tau, round(cp / tau); atol=1e-9) ||
        error("checkpoint $cp not an integer multiple of tau $tau")
end

const q = 3                       # spin-1 local dimension (S^z = +1, 0, -1)
const p = q^2                     # operator (ket (x) bra) super-index

pair_index(a, b) = b + q * (a - 1)          # |m_a, m_b> two-site basis
operator_index(ket, bra) = ket + q * (bra - 1)

# ---- spin-1 operators, basis order S^z = +1, 0, -1 (matches the oracle) ----
const SQRT2 = sqrt(2.0)
const SP = [0.0 SQRT2 0.0; 0.0 0.0 SQRT2; 0.0 0.0 0.0]   # S^+
const SM = collect(transpose(SP))                        # S^-
const SZ = Diagonal([1.0, 0.0, -1.0])
const SZVAL = [1.0, 0.0, -1.0]

# Two-site S.S = 1/2 (S^+ S^- + S^- S^+) + S^z S^z, built real-symmetric.
# kron(A,B) indexes site1 as the high leg: row = q*(a-1)+b == pair_index(a,b).
const SS_BOND = 0.5 .* (kron(SP, SM) .+ kron(SM, SP)) .+ kron(Matrix(SZ), Matrix(SZ))
const H_BOND = SS_BOND .+ (1.0 / 3.0) .* (SS_BOND * SS_BOND)   # AKLT bond, 9x9
const SZSZ_BOND = kron(Matrix(SZ), Matrix(SZ))                 # <S^z_i S^z_{i+1}>

norm(H_BOND - H_BOND') < 1e-12 || error("AKLT bond is not Hermitian")

# eigenvalue self-check: AKLT bond = 2 P_2 - 2/3  ->  {-2/3 (x4), 4/3 (x5)}
let ev = sort(real(eigvals(Symmetric(H_BOND))))
    expected = vcat(fill(-2.0 / 3.0, 4), fill(4.0 / 3.0, 5))
    maximum(abs.(ev .- expected)) < 1e-10 ||
        error("AKLT bond spectrum wrong: $ev")
end

# exp(-delta * H_BOND) for the plain spin bond (Hermitian 9x9 matrix exponential)
spin_gate(delta) = exp(Symmetric(-delta .* H_BOND))

function supergate(gate)
    result = zeros(Float64, p, p, p, p)
    for bra1 in 1:q, bra2 in 1:q, kin1 in 1:q, kin2 in 1:q, kout1 in 1:q, kout2 in 1:q
        pin1 = operator_index(kin1, bra1)
        pin2 = operator_index(kin2, bra2)
        pout1 = operator_index(kout1, bra1)
        pout2 = operator_index(kout2, bra2)
        result[pout1, pout2, pin1, pin2] =
            gate[pair_index(kout1, kout2), pair_index(kin1, kin2)]
    end
    return result
end

function absorb_layer(gamma1, gamma2, lambda_neighbor, lambda_center, gate, dc, cutoff)
    chi_neighbor = length(lambda_neighbor)
    theta = zeros(Float64, chi_neighbor, p, p, chi_neighbor)
    for p1 in 1:p, p2 in 1:p
        left = (lambda_neighbor .* gamma1[:, p1, :]) .* transpose(lambda_center)
        right = gamma2[:, p2, :] .* transpose(lambda_neighbor)
        theta[:, p1, p2, :] = left * right
    end

    left_link = Index(chi_neighbor, "Boundary,side=left")
    right_link = Index(chi_neighbor, "Boundary,side=right")
    pin1 = Index(p, "OperatorSite,site=1,in")
    pin2 = Index(p, "OperatorSite,site=2,in")
    pout1 = Index(p, "OperatorSite,site=1,out")
    pout2 = Index(p, "OperatorSite,site=2,out")
    boundary = ITensor(theta, left_link, pin1, pin2, right_link)
    layer = ITensor(gate, pout1, pout2, pin1, pin2)
    enlarged = layer * boundary
    U, S, V = svd(enlarged, left_link, pout1; maxdim=dc, cutoff=cutoff)
    enlarged_norm = norm(enlarged)
    discarded = norm(enlarged - U * S * V)^2 / enlarged_norm^2
    ulink = only(commoninds(U, S))
    vlink = only(commoninds(S, V))
    chi_new = dim(ulink)
    singular_values = [real(S[ulink => n, vlink => n]) for n in 1:chi_new]
    normalization = maximum(abs, singular_values)
    isfinite(normalization) && normalization > 0 || error("non-finite singular normalization")
    lambda_new = singular_values ./ normalization
    Uarray = Array(U, left_link, pout1, ulink)
    Varray = Array(V, vlink, pout2, right_link)
    gamma1_new = Uarray ./ reshape(lambda_neighbor, chi_neighbor, 1, 1)
    gamma2_new = Varray ./ reshape(lambda_neighbor, 1, 1, chi_neighbor)
    return gamma1_new, gamma2_new, lambda_new, log(normalization), discarded
end

# base^exponent with running max-element rescale; returns (matrix, log-of-scale)
function scaled_power(matrix, exponent)
    result = Matrix{Float64}(I, size(matrix, 1), size(matrix, 2))
    log_result = 0.0
    base_scale = maximum(abs, matrix)
    base = matrix / base_scale
    log_base = log(base_scale)
    n = exponent
    while n > 0
        if isodd(n)
            product = result * base
            scale = maximum(abs, product)
            result = product / scale
            log_result += log_base + log(scale)
        end
        n ÷= 2
        n == 0 && break
        square = base * base
        scale = maximum(abs, square)
        base = square / scale
        log_base = 2 * log_base + log(scale)
    end
    return result, log_result
end

# <O> for a single bond O (pair basis) plus the per-site log Z of the L-site
# ring: value = Tr[impurity . T^{cells-1}] / Tr[T^{cells}], logz_spatial per site.
function impurity_expectation(gamma_a, gamma_b, lambda_a, lambda_b, observable, L)
    chi_a = length(lambda_a)
    chi_b = length(lambda_b)
    tensor_a = [gamma_a[:, physical, :] .* transpose(lambda_b) for physical in 1:p]
    tensor_b = [gamma_b[:, physical, :] .* transpose(lambda_a) for physical in 1:p]
    trace_a = zeros(Float64, chi_a, chi_b)
    trace_b = zeros(Float64, chi_b, chi_a)
    for state in 1:q
        physical = operator_index(state, state)
        trace_a .+= tensor_a[physical]
        trace_b .+= tensor_b[physical]
    end

    impurity_ab = zeros(Float64, chi_a, chi_a)
    impurity_ba = zeros(Float64, chi_b, chi_b)
    for p1 in 1:p, p2 in 1:p
        ket1 = mod(p1 - 1, q) + 1
        bra1 = div(p1 - 1, q) + 1
        ket2 = mod(p2 - 1, q) + 1
        bra2 = div(p2 - 1, q) + 1
        weight = observable[pair_index(bra1, bra2), pair_index(ket1, ket2)]
        impurity_ab .+= weight .* (tensor_a[p1] * tensor_b[p2])
        impurity_ba .+= weight .* (tensor_b[p1] * tensor_a[p2])
    end

    cells = L ÷ 2
    pair_ab = trace_a * trace_b
    pair_ba = trace_b * trace_a
    denominator_matrix, denominator_log = scaled_power(pair_ab, cells)
    power_ab, power_ab_log = scaled_power(pair_ab, cells - 1)
    power_ba, power_ba_log = scaled_power(pair_ba, cells - 1)
    denominator = tr(denominator_matrix)
    value_ab = exp(power_ab_log - denominator_log) * tr(impurity_ab * power_ab) / denominator
    value_ba = exp(power_ba_log - denominator_log) * tr(impurity_ba * power_ba) / denominator
    logz_spatial = (denominator_log + log(abs(denominator))) / L    # per site
    return real((value_ab + value_ba) / 2), real(value_ab), real(value_ba), logz_spatial
end

struct Record
    L::Int
    beta::Float64
    tau::Float64
    dc::Int
    energy::Float64
    szsz::Float64
    free_energy::Float64
    energy_ab::Float64
    energy_ba::Float64
    chi_a::Int
    chi_b::Int
    max_discarded::Float64
    wall::Float64
end

function run_cooling(tau, dc)
    gamma_a = zeros(Float64, 1, p, 1)
    gamma_b = zeros(Float64, 1, p, 1)
    for state in 1:q
        gamma_a[1, operator_index(state, state), 1] = 1.0
        gamma_b[1, operator_index(state, state), 1] = 1.0
    end
    lambda_a = [1.0]
    lambda_b = [1.0]
    half_gate = supergate(spin_gate(tau / 2))
    full_gate = supergate(spin_gate(tau))
    steps = round(Int, beta_max / tau)
    checkpoint_steps = Dict(round(Int, cp / tau) => cp for cp in checkpoints)
    progress_every = max(1, steps ÷ 20)
    max_discarded = 0.0
    lognorm_site = 0.0              # accumulated per-site log-normalization
    t0 = time()
    records = Record[]

    for step in 1:steps
        gamma_a, gamma_b, lambda_b, logn1, d1 =
            absorb_layer(gamma_a, gamma_b, lambda_a, lambda_b, half_gate, dc, cutoff)
        gamma_b, gamma_a, lambda_a, logn2, d2 =
            absorb_layer(gamma_b, gamma_a, lambda_b, lambda_a, full_gate, dc, cutoff)
        gamma_a, gamma_b, lambda_b, logn3, d3 =
            absorb_layer(gamma_a, gamma_b, lambda_a, lambda_b, half_gate, dc, cutoff)
        lognorm_site += 0.5 * (logn1 + logn2 + logn3)
        max_discarded = max(max_discarded, d1, d2, d3)
        if step == 1 || step % progress_every == 0
            @printf("PROGRESS step tau=%.5g Dc=%d step=%d/%d beta=%.5g chi=[%d,%d] disc=%.3e wall=%.1fs\n",
                    tau, dc, step, steps, step * tau, length(lambda_a), length(lambda_b),
                    max(d1, d2, d3), time() - t0)
            flush(stdout)
        end
        if haskey(checkpoint_steps, step)
            cp = checkpoint_steps[step]
            wall = time() - t0
            for L in Ls
                energy, e_ab, e_ba, logz_sp =
                    impurity_expectation(gamma_a, gamma_b, lambda_a, lambda_b, H_BOND, L)
                szsz, _, _, _ =
                    impurity_expectation(gamma_a, gamma_b, lambda_a, lambda_b, SZSZ_BOND, L)
                free_energy = -(lognorm_site + logz_sp) / cp
                push!(records, Record(L, cp, tau, dc, energy, szsz, free_energy, e_ab, e_ba,
                                      length(lambda_a), length(lambda_b), max_discarded, wall))
                @printf(
                    "PROGRESS point tau=%.5g Dc=%d beta=%.6g L=%d energy=%.12g szsz=%.10g f=%.12g e_ab=%.10g e_ba=%.10g chi=[%d,%d] maxdisc=%.3e wall=%.1fs\n",
                    tau, dc, cp, L, energy, szsz, free_energy, e_ab, e_ba,
                    length(lambda_a), length(lambda_b), max_discarded, wall)
                flush(stdout)
            end
        end
    end
    return records
end

@printf(
    "PROGRESS stage=start model=aklt-chain method=ltrg Ls=%s betas=%s taus=%s dcs=%s cutoff=%.2e\n",
    join(Ls, ","), join(checkpoints, ","), join(taus, ","), join(dcs, ","), cutoff)
flush(stdout)

open(grid_path, "w") do io
    println(io, "L,beta,tau,Dc,energy_per_site,szsz_r1,free_energy_per_site,energy_ab,energy_ba,chi_a,chi_b,max_discarded,wall_s")
end

all_records = Record[]
for dc in dcs, tau in taus
    @printf("PROGRESS stage=cooling-begin tau=%.5g Dc=%d steps=%d beta_max=%.6g\n",
            tau, dc, round(Int, beta_max / tau), beta_max)
    flush(stdout)
    recs = run_cooling(tau, dc)
    append!(all_records, recs)
    open(grid_path, "a") do io
        for r in recs
            @printf(io, "%d,%.17g,%.17g,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%d,%d,%.17g,%.6g\n",
                    r.L, r.beta, r.tau, r.dc, r.energy, r.szsz, r.free_energy,
                    r.energy_ab, r.energy_ba, r.chi_a, r.chi_b, r.max_discarded, r.wall)
        end
    end
end

# tau -> 0 extrapolation (linear in tau^2) per (L, beta, Dc) for energy and szsz
function extrapolate_tau0(vals, taus2)
    if length(vals) == 1
        return vals[1], 0.0, 0.0
    end
    A = hcat(ones(length(taus2)), taus2)
    coef = A \ vals
    resid = vals - A * coef
    return coef[1], coef[2], sqrt(sum(abs2, resid) / length(resid))
end

const E0_ORACLE = -2.0 / 3.0
const SZSZ_ORACLE = -4.0 / 9.0

# (L, Dc, beta) -> tau0 energy, szsz
tau0_entries = NamedTuple[]
for L in Ls, dc in dcs, cp in checkpoints
    recs = filter(r -> r.L == L && r.dc == dc && r.beta == cp, all_records)
    isempty(recs) && continue
    recs = sort(recs; by = r -> r.tau)
    taus2 = [r.tau^2 for r in recs]
    e0t, eslope, erms = extrapolate_tau0([r.energy for r in recs], taus2)
    s0t, _, _ = extrapolate_tau0([r.szsz for r in recs], taus2)
    f0t, _, _ = extrapolate_tau0([r.free_energy for r in recs], taus2)
    push!(tau0_entries, (L=L, Dc=dc, beta=cp, energy_tau0=e0t, szsz_tau0=s0t,
                         free_energy_tau0=f0t, slope_tau2=eslope, fit_rms=erms))
end

Lmax = maximum(Ls)
dcmax = maximum(dcs)
frontier = sort(filter(e -> e.L == Lmax && e.Dc == dcmax, tau0_entries); by = e -> e.beta)
headline = frontier[end]
# Dc-convergence delta at (Lmax, beta_max)
dc_at_bmax = sort(filter(e -> e.L == Lmax && e.beta == beta_max, tau0_entries); by = e -> e.Dc)
dc_delta = length(dc_at_bmax) > 1 ?
    abs(dc_at_bmax[end].energy_tau0 - dc_at_bmax[end - 1].energy_tau0) : NaN

open(output_path, "w") do io
    println(io, "{")
    println(io, "  \"model\": \"aklt-chain\", \"method\": \"ltrg\",")
    println(io, "  \"convention\": \"H = sum_bond [S_i.S_j + (1/3)(S_i.S_j)^2], J=1, PBC\",")
    @printf(io, "  \"cutoff\": %.2e,\n", cutoff)
    @printf(io, "  \"Ls\": [%s], \"betas\": [%s], \"taus\": [%s], \"Dcs\": [%s],\n",
            join(Ls, ","), join(checkpoints, ","), join(taus, ","), join(dcs, ","))
    println(io, "  \"route\": \"baseline single-layer linear-cooling LTRG; symmetric Trotter; one cooling to beta_max, checkpoint measurement; large L = thermodynamic limit\",")
    @printf(io, "  \"oracle_e0_per_site\": %.17g,\n", E0_ORACLE)
    @printf(io, "  \"oracle_szsz_r1\": %.17g,\n", SZSZ_ORACLE)
    println(io, "  \"tau0\": [")
    for (i, e) in enumerate(tau0_entries)
        @printf(io, "    {\"L\": %d, \"Dc\": %d, \"beta\": %.6g, \"energy_tau0\": %.17g, \"szsz_tau0\": %.17g, \"free_energy_tau0\": %.17g, \"slope_tau2\": %.6g, \"fit_rms\": %.3e}%s\n",
                e.L, e.Dc, e.beta, e.energy_tau0, e.szsz_tau0, e.free_energy_tau0,
                e.slope_tau2, e.fit_rms, i == length(tau0_entries) ? "" : ",")
    end
    println(io, "  ],")
    @printf(io, "  \"L_thermo\": %d,\n", Lmax)
    @printf(io, "  \"Dc_max\": %d,\n", dcmax)
    @printf(io, "  \"beta_reach\": %.6g,\n", headline.beta)
    @printf(io, "  \"energy_per_site\": %.17g,\n", headline.energy_tau0)
    @printf(io, "  \"energy_rel_err\": %.6e,\n", abs(headline.energy_tau0 - E0_ORACLE) / abs(E0_ORACLE))
    @printf(io, "  \"szsz_r1\": %.17g,\n", headline.szsz_tau0)
    @printf(io, "  \"szsz_rel_err\": %.6e,\n", abs(headline.szsz_tau0 - SZSZ_ORACLE) / abs(SZSZ_ORACLE))
    @printf(io, "  \"free_energy_per_site\": %.17g,\n", headline.free_energy_tau0)
    @printf(io, "  \"dc_convergence_delta\": %.6e\n", dc_delta)
    println(io, "}")
end

@printf("FINAL beta_reach=%.6g L_thermo=%d Dc_max=%d energy=%.15g rel_err=%.4e szsz=%.12g output=%s\n",
        headline.beta, Lmax, dcmax, headline.energy_tau0,
        abs(headline.energy_tau0 - E0_ORACLE) / abs(E0_ORACLE), headline.szsz_tau0, output_path)
flush(stdout)
