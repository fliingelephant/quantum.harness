using ITensors
using LinearAlgebra
using Printf

# LTRG frontier driver for hubbard-1d-lieb-wu.
#
# Physics core (hubbard_bonds, fermion_gate, supergate, absorb_layer,
# scaled_power, impurity_expectation) is COPIED VERBATIM from the validated
# hubbard_ltrg.jl (md5 6c78f719...). Only the driver differs:
#   * cool ONCE to beta_max and measure u(beta) at a set of beta checkpoints
#     (measuring after a complete symmetric Trotter iteration k reproduces
#      exactly what the base script produces for beta = k*tau);
#   * measure at several chain lengths L after one cooling (L enters only the
#     final spatial trace via cells = L/2 -> large L = thermodynamic limit);
#   * per-checkpoint wall-clock timing for budgeting.
# Observable: per-site internal energy u = <H>/L of the physical Hamiltonian
#   H = -t Σ(c†c + h.c.) + U Σ n↑n↓, evolving ρ ~ e^{-β(H - (U/2)N)} (half filling).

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
t_hop = parse(Float64, get(args, "--t", "1.0"))
U_hubbard = parse(Float64, get(args, "--U", "4.0"))
output_path = args["--output"]
grid_path = args["--grid"]

all(iseven, Ls) || error("baseline two-site-unit-cell LTRG requires even L")
for tau in taus, cp in checkpoints
    isapprox(cp / tau, round(cp / tau); atol=1e-9) ||
        error("checkpoint $cp not an integer multiple of tau $tau")
end

q = 4
p = q^2
chemical_potential = U_hubbard / 2

pair_index(a, b) = b + q * (a - 1)
operator_index(ket, bra) = ket + q * (bra - 1)

local_occupations = ((0, 0), (1, 0), (0, 1), (1, 1))

function pair_bits(site1, site2)
    return Int[
        local_occupations[site1][1],
        local_occupations[site1][2],
        local_occupations[site2][1],
        local_occupations[site2][2],
    ]
end

function state_from_bits(bits)
    site1 = findfirst(==((bits[1], bits[2])), local_occupations)
    site2 = findfirst(==((bits[3], bits[4])), local_occupations)
    return pair_index(site1, site2)
end

function annihilate(bits, orbital)
    bits[orbital] == 0 && return nothing
    sign = isodd(sum(@view bits[1:(orbital - 1)])) ? -1.0 : 1.0
    result = copy(bits)
    result[orbital] = 0
    return result, sign
end

function create(bits, orbital)
    bits[orbital] == 1 && return nothing
    sign = isodd(sum(@view bits[1:(orbital - 1)])) ? -1.0 : 1.0
    result = copy(bits)
    result[orbital] = 1
    return result, sign
end

function add_hop!(matrix, ket, create_orbital, annihilate_orbital, coefficient)
    first = annihilate(pair_bits(div(ket - 1, q) + 1, mod(ket - 1, q) + 1), annihilate_orbital)
    first === nothing && return
    second = create(first[1], create_orbital)
    second === nothing && return
    matrix[state_from_bits(second[1]), ket] += coefficient * first[2] * second[2]
end

function hubbard_bonds(t, U, mu)
    physical = zeros(Float64, q^2, q^2)
    evolution = zeros(Float64, q^2, q^2)
    density = zeros(Float64, q^2, q^2)
    for site1 in 1:q, site2 in 1:q
        ket = pair_index(site1, site2)
        bits = pair_bits(site1, site2)
        onsite = (U / 2) * (bits[1] * bits[2] + bits[3] * bits[4])
        particles = sum(bits)
        physical[ket, ket] += onsite
        evolution[ket, ket] += onsite - (mu / 2) * particles
        density[ket, ket] = particles / 2
        for spin_offset in 0:1
            orbital1 = 1 + spin_offset
            orbital2 = 3 + spin_offset
            add_hop!(physical, ket, orbital1, orbital2, -t)
            add_hop!(physical, ket, orbital2, orbital1, -t)
            add_hop!(evolution, ket, orbital1, orbital2, -t)
            add_hop!(evolution, ket, orbital2, orbital1, -t)
        end
    end
    return physical, evolution, density
end

hphysical, hevolution, density_bond =
    hubbard_bonds(t_hop, U_hubbard, chemical_potential)
norm(hphysical - hphysical') < 1e-12 || error("physical Hubbard bond is not Hermitian")
norm(hevolution - hevolution') < 1e-12 || error("evolution Hubbard bond is not Hermitian")

function fermion_gate(delta, hlocal)
    s1 = Index(q, "site=1,Electron")
    s2 = Index(q, "site=2,Electron")
    htensor = ITensor(prime(s1), prime(s2), s1, s2)
    for aout in 1:q, bout in 1:q, ain in 1:q, bin in 1:q
        htensor[prime(s1) => aout, prime(s2) => bout, s1 => ain, s2 => bin] =
            hlocal[pair_index(aout, bout), pair_index(ain, bin)]
    end
    gtensor = exp(-delta * htensor)
    gate = zeros(Float64, q^2, q^2)
    for aout in 1:q, bout in 1:q, ain in 1:q, bin in 1:q
        gate[pair_index(aout, bout), pair_index(ain, bin)] = real(
            gtensor[prime(s1) => aout, prime(s2) => bout, s1 => ain, s2 => bin],
        )
    end
    return gate
end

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

function scaled_power(matrix, exponent)
    result = Matrix{Float64}(I, size(matrix, 1), size(matrix, 2))
    log_result = 0.0
    base_scale = maximum(abs, matrix)
    base = matrix / base_scale
    log_base = log(base_scale)
    spatial_factors = Float64[]
    n = exponent
    while n > 0
        if isodd(n)
            product = result * base
            scale = maximum(abs, product)
            push!(spatial_factors, scale)
            result = product / scale
            log_result += log_base + log(scale)
        end
        n ÷= 2
        n == 0 && break
        square = base * base
        scale = maximum(abs, square)
        push!(spatial_factors, scale)
        base = square / scale
        log_base = 2 * log_base + log(scale)
    end
    return result, log_result, spatial_factors
end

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
        weight_ab = observable[pair_index(bra1, bra2), pair_index(ket1, ket2)]
        weight_ba = observable[pair_index(bra1, bra2), pair_index(ket1, ket2)]
        impurity_ab .+= weight_ab .* (tensor_a[p1] * tensor_b[p2])
        impurity_ba .+= weight_ba .* (tensor_b[p1] * tensor_a[p2])
    end

    cells = L ÷ 2
    pair_ab = trace_a * trace_b
    pair_ba = trace_b * trace_a
    denominator_matrix, denominator_log, spatial_factors = scaled_power(pair_ab, cells)
    power_ab, power_ab_log, _ = scaled_power(pair_ab, cells - 1)
    power_ba, power_ba_log, _ = scaled_power(pair_ba, cells - 1)
    denominator = tr(denominator_matrix)
    value_ab = exp(power_ab_log - denominator_log) * tr(impurity_ab * power_ab) / denominator
    value_ba = exp(power_ba_log - denominator_log) * tr(impurity_ba * power_ba) / denominator
    return real((value_ab + value_ba) / 2), real(value_ab), real(value_ba)
end

# --- driver: one cooling to beta_max, measure at checkpoints for every L -------

struct Record
    L::Int
    beta::Float64
    tau::Float64
    dc::Int
    energy::Float64
    density::Float64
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
    half_gate = supergate(fermion_gate(tau / 2, hevolution))
    full_gate = supergate(fermion_gate(tau, hevolution))
    steps = round(Int, beta_max / tau)
    checkpoint_steps = Dict(round(Int, cp / tau) => cp for cp in checkpoints)
    progress_every = max(1, steps ÷ 20)
    max_discarded = 0.0
    t0 = time()
    records = Record[]

    for step in 1:steps
        gamma_a, gamma_b, lambda_b, _, d1 =
            absorb_layer(gamma_a, gamma_b, lambda_a, lambda_b, half_gate, dc, cutoff)
        gamma_b, gamma_a, lambda_a, _, d2 =
            absorb_layer(gamma_b, gamma_a, lambda_b, lambda_a, full_gate, dc, cutoff)
        gamma_a, gamma_b, lambda_b, _, d3 =
            absorb_layer(gamma_a, gamma_b, lambda_a, lambda_b, half_gate, dc, cutoff)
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
                energy, e_ab, e_ba =
                    impurity_expectation(gamma_a, gamma_b, lambda_a, lambda_b, hphysical, L)
                density, _, _ =
                    impurity_expectation(gamma_a, gamma_b, lambda_a, lambda_b, density_bond, L)
                push!(records, Record(L, cp, tau, dc, energy, density, e_ab, e_ba,
                                      length(lambda_a), length(lambda_b), max_discarded, wall))
                @printf(
                    "PROGRESS point tau=%.5g Dc=%d beta=%.6g L=%d energy=%.10g density=%.8g e_ab=%.8g e_ba=%.8g chi=[%d,%d] maxdisc=%.3e wall=%.1fs\n",
                    tau, dc, cp, L, energy, density, e_ab, e_ba,
                    length(lambda_a), length(lambda_b), max_discarded, wall)
                flush(stdout)
            end
        end
    end
    return records
end

@printf(
    "PROGRESS stage=start model=hubbard-1d-lieb-wu method=ltrg-frontier Ls=%s betas=%s taus=%s dcs=%s t=%.6g U=%.6g mu=%.6g cutoff=%.2e\n",
    join(Ls, ","), join(checkpoints, ","), join(taus, ","), join(dcs, ","),
    t_hop, U_hubbard, chemical_potential, cutoff)
flush(stdout)

open(grid_path, "w") do io
    println(io, "L,beta,t,U,mu,tau,Dc,energy_per_site,density,energy_ab,energy_ba,chi_a,chi_b,max_discarded,wall_s")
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
            @printf(io, "%d,%.17g,%.17g,%.17g,%.17g,%.17g,%d,%.17g,%.17g,%.17g,%.17g,%d,%d,%.17g,%.6g\n",
                    r.L, r.beta, t_hop, U_hubbard, chemical_potential, r.tau, r.dc,
                    r.energy, r.density, r.energy_ab, r.energy_ba, r.chi_a, r.chi_b,
                    r.max_discarded, r.wall)
        end
    end
end

# tau -> 0 extrapolation (linear in tau^2) per (L, beta, Dc)
function extrapolate_tau0(recs)
    x = [r.tau^2 for r in recs]
    y = [r.energy for r in recs]
    if length(recs) == 1
        return y[1], 0.0, 0.0
    end
    A = hcat(ones(length(x)), x)
    coef = A \ y
    resid = y - A * coef
    return coef[1], coef[2], sqrt(sum(abs2, resid) / length(resid))
end

Lmax = maximum(Ls)
dcmax = maximum(dcs)

# per (L, Dc, beta): tau->0 extrapolated energy
tau0_entries = Tuple{Int,Int,Float64,Float64,Float64,Float64}[]  # (L, Dc, beta, e_tau0, slope, fit_rms)
for L in Ls, dc in dcs, cp in checkpoints
    recs = filter(r -> r.L == L && r.dc == dc && r.beta == cp, all_records)
    isempty(recs) && continue
    e0t, slope, rms = extrapolate_tau0(recs)
    push!(tau0_entries, (L, dc, cp, e0t, slope, rms))
end

# T^2 extrapolation beta->inf of the tau0 energies at (Lmax, dcmax):
#   u(beta) = e0 + a / beta^2, fit on the largest few beta checkpoints.
frontier = sort(filter(e -> e[1] == Lmax && e[2] == dcmax, tau0_entries); by = e -> e[3])
use = frontier[max(1, length(frontier) - 3):end]   # up to 4 largest-beta points
e0_extrap = frontier[end][4]
if length(use) >= 2
    Ab = hcat(ones(length(use)), [1.0 / e[3]^2 for e in use])
    e0_extrap = (Ab \ [e[4] for e in use])[1]
end
beta_reach = frontier[end][3]
u_at_reach = frontier[end][4]

open(output_path, "w") do io
    println(io, "{")
    @printf(io, "  \"model\": \"hubbard-1d-lieb-wu\", \"method\": \"ltrg\",\n")
    @printf(io, "  \"t\": %.17g, \"U\": %.17g, \"mu\": %.17g, \"cutoff\": %.2e,\n",
            t_hop, U_hubbard, chemical_potential, cutoff)
    @printf(io, "  \"Ls\": [%s], \"betas\": [%s], \"taus\": [%s], \"Dcs\": [%s],\n",
            join(Ls, ","), join(checkpoints, ","), join(taus, ","), join(dcs, ","))
    println(io, "  \"route\": \"baseline single-layer linear-cooling LTRG; one cooling to beta_max, checkpoint measurement; L=large is thermodynamic\",")
    println(io, "  \"tau0\": [")
    for (i, e) in enumerate(tau0_entries)
        @printf(io, "    {\"L\": %d, \"Dc\": %d, \"beta\": %.6g, \"energy_tau0\": %.17g, \"slope_tau2\": %.6g, \"fit_rms\": %.3e}%s\n",
                e[1], e[2], e[3], e[4], e[5], e[6], i == length(tau0_entries) ? "" : ",")
    end
    println(io, "  ],")
    @printf(io, "  \"beta_reach\": %.6g,\n", beta_reach)
    @printf(io, "  \"L_thermo\": %d,\n", Lmax)
    @printf(io, "  \"Dc_max\": %d,\n", dcmax)
    @printf(io, "  \"u_at_beta_reach_tau0\": %.17g,\n", u_at_reach)
    @printf(io, "  \"e0_betainf_extrap_T2\": %.17g\n", e0_extrap)
    println(io, "}")
end

@printf("FINAL beta_reach=%.6g L_thermo=%d Dc_max=%d u_at_reach=%.15g e0_T2_extrap=%.15g output=%s\n",
        beta_reach, Lmax, dcmax, u_at_reach, e0_extrap, output_path)
flush(stdout)
