using ITensors
using LinearAlgebra
using Printf

args = Dict{String, String}()
for i in 1:2:length(ARGS)
    args[ARGS[i]] = ARGS[i + 1]
end

L = parse(Int, args["--L"])
beta = parse(Float64, args["--beta"])
taus = parse.(Float64, split(args["--taus"], ","))
dcs = parse.(Int, split(args["--dcs"], ","))
cutoff = parse(Float64, get(args, "--cutoff", "1e-12"))
t_hop = parse(Float64, get(args, "--t", "1.0"))
U_hubbard = parse(Float64, get(args, "--U", "4.0"))
output_path = args["--output"]
grid_path = args["--grid"]

iseven(L) || error("baseline two-site-unit-cell LTRG requires even L")
all(tau -> isapprox(beta / tau, round(beta / tau); atol=1e-10), taus) ||
    error("every beta/tau must be integral")

q = 4
p = q^2
chemical_potential = U_hubbard / 2

pair_index(a, b) = b + q * (a - 1)
operator_index(ket, bra) = ket + q * (bra - 1)

# Local states are |0>, |up>, |down>, |up down>. Within a two-site gate,
# fermionic orbitals are ordered (1up, 1down, 2up, 2down).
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
onsite_bond = zeros(Float64, q^2, q^2)
for site1 in 1:q, site2 in 1:q
    ket = pair_index(site1, site2)
    bits = pair_bits(site1, site2)
    onsite_bond[ket, ket] =
        (U_hubbard / 2) * (bits[1] * bits[2] + bits[3] * bits[4])
end
hopping_bond = hphysical - onsite_bond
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

function impurity_expectation(
    gamma_a,
    gamma_b,
    lambda_a,
    lambda_b,
    observable,
    L,
)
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
    return (
        real((value_ab + value_ba) / 2),
        denominator_log,
        denominator,
        spatial_factors,
        real(value_ab),
        real(value_ba),
    )
end

function run_point(tau, dc)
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
    steps = round(Int, beta / tau)
    beta_used = steps * tau
    progress_every = max(1, steps ÷ 8)
    lognorm_site = 0.0
    max_discarded = 0.0
    final_discarded = 0.0
    normalization_min = Inf
    normalization_max = -Inf

    for step in 1:steps
        gamma_a, gamma_b, lambda_b, logn1, discarded1 =
            absorb_layer(gamma_a, gamma_b, lambda_a, lambda_b, half_gate, dc, cutoff)
        gamma_b, gamma_a, lambda_a, logn2, discarded2 =
            absorb_layer(gamma_b, gamma_a, lambda_b, lambda_a, full_gate, dc, cutoff)
        gamma_a, gamma_b, lambda_b, logn3, discarded3 =
            absorb_layer(gamma_a, gamma_b, lambda_a, lambda_b, half_gate, dc, cutoff)
        lognorm_site += 0.5 * (logn1 + logn2 + logn3)
        final_discarded = max(discarded1, discarded2, discarded3)
        max_discarded = max(max_discarded, final_discarded)
        normalization_min = min(normalization_min, logn1, logn2, logn3)
        normalization_max = max(normalization_max, logn1, logn2, logn3)
        if step == 1 || step == steps || step % progress_every == 0
            @printf(
                "PROGRESS tau=%.5g Dc=%d step=%d/%d beta=%.8g chi_a=%d chi_b=%d discarded=%.6e logn=[%.6e,%.6e,%.6e]\n",
                tau,
                dc,
                step,
                steps,
                step * tau,
                length(lambda_a),
                length(lambda_b),
                final_discarded,
                logn1,
                logn2,
                logn3,
            )
            flush(stdout)
        end
    end

    energy, denominator_log, denominator, spatial_factors, energy_ab, energy_ba = impurity_expectation(
        gamma_a,
        gamma_b,
        lambda_a,
        lambda_b,
        hphysical,
        L,
    )
    density, _, _, _, density_ab, density_ba = impurity_expectation(
        gamma_a,
        gamma_b,
        lambda_a,
        lambda_b,
        density_bond,
        L,
    )
    onsite, _, _, _, onsite_ab, onsite_ba = impurity_expectation(
        gamma_a,
        gamma_b,
        lambda_a,
        lambda_b,
        onsite_bond,
        L,
    )
    hopping, _, _, _, hopping_ab, hopping_ba = impurity_expectation(
        gamma_a,
        gamma_b,
        lambda_a,
        lambda_b,
        hopping_bond,
        L,
    )
    logz_per_site = denominator_log / L + log(abs(denominator)) / L + lognorm_site
    free_energy_evolution = -logz_per_site / beta
    return (
        tau=tau,
        dc=dc,
        steps=steps,
        beta_used=beta_used,
        energy=energy,
        energy_ab=energy_ab,
        energy_ba=energy_ba,
        density=density,
        density_ab=density_ab,
        density_ba=density_ba,
        onsite=onsite,
        onsite_ab=onsite_ab,
        onsite_ba=onsite_ba,
        hopping=hopping,
        hopping_ab=hopping_ab,
        hopping_ba=hopping_ba,
        free_energy_evolution=free_energy_evolution,
        logz_per_site=logz_per_site,
        chi_a=length(lambda_a),
        chi_b=length(lambda_b),
        max_discarded=max_discarded,
        final_discarded=final_discarded,
        normalization_log_min=normalization_min,
        normalization_log_max=normalization_max,
        spatial_factor_min=minimum(spatial_factors),
        spatial_factor_max=maximum(spatial_factors),
    )
end

@printf(
    "PROGRESS stage=start model=hubbard-1d-lieb-wu method=ltrg L=%d beta=%.8g t=%.8g U=%.8g mu=%.8g taus=%s dcs=%s cutoff=%.3e\n",
    L,
    beta,
    t_hop,
    U_hubbard,
    chemical_potential,
    join(taus, ","),
    join(dcs, ","),
    cutoff,
)
flush(stdout)

open(grid_path, "w") do io
    println(io, "L,beta,t,U,mu,tau,Dc,steps,energy_per_site,density,free_energy_evolution_per_site,logz_per_site,chi_a,chi_b,max_discarded,final_discarded,normalization_log_min,normalization_log_max,spatial_factor_min,spatial_factor_max")
end

points = NamedTuple[]
for dc in dcs, tau in taus
    point = run_point(tau, dc)
    push!(points, point)
    open(grid_path, "a") do io
        @printf(
            io,
            "%d,%.17g,%.17g,%.17g,%.17g,%.17g,%d,%d,%.17g,%.17g,%.17g,%.17g,%d,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n",
            L,
            beta,
            t_hop,
            U_hubbard,
            chemical_potential,
            point.tau,
            point.dc,
            point.steps,
            point.energy,
            point.density,
            point.free_energy_evolution,
            point.logz_per_site,
            point.chi_a,
            point.chi_b,
            point.max_discarded,
            point.final_discarded,
            point.normalization_log_min,
            point.normalization_log_max,
            point.spatial_factor_min,
            point.spatial_factor_max,
        )
        flush(io)
    end
    @printf(
        "PROGRESS stage=point-complete tau=%.5g Dc=%d energy=%.12g energy_ab=%.12g energy_ba=%.12g onsite=%.12g hopping=%.12g hopping_ab=%.12g hopping_ba=%.12g density=%.12g free_energy_K=%.12g max_discarded=%.6e\n",
        point.tau,
        point.dc,
        point.energy,
        point.energy_ab,
        point.energy_ba,
        point.onsite,
        point.hopping,
        point.hopping_ab,
        point.hopping_ba,
        point.density,
        point.free_energy_evolution,
        point.max_discarded,
    )
    flush(stdout)
end

extrapolations = NamedTuple[]
for dc in dcs
    selected = sort(filter(point -> point.dc == dc, points); by=point -> point.tau)
    x = [point.tau^2 for point in selected]
    design = hcat(ones(length(x)), x)
    energy_values = [point.energy for point in selected]
    energy_fit = design \ energy_values
    energy_residual = energy_values - design * energy_fit
    density_values = [point.density for point in selected]
    density_fit = design \ density_values
    push!(
        extrapolations,
        (
            dc=dc,
            energy_tau0=energy_fit[1],
            density_tau0=density_fit[1],
            slope=energy_fit[2],
            fit_rms=sqrt(sum(abs2, energy_residual) / length(energy_residual)),
        ),
    )
end
headline = only(filter(item -> item.dc == maximum(dcs), extrapolations))
dc_sorted = sort(extrapolations; by=item -> item.dc)
dc_delta = length(dc_sorted) > 1 ? abs(dc_sorted[end].energy_tau0 - dc_sorted[end - 1].energy_tau0) : NaN

open(output_path, "w") do io
    println(io, "{")
    @printf(io, "  \"L\": %d,\n", L)
    @printf(io, "  \"beta\": %.17g,\n", beta)
    @printf(io, "  \"t\": %.17g,\n", t_hop)
    @printf(io, "  \"U\": %.17g,\n", U_hubbard)
    @printf(io, "  \"mu\": %.17g,\n", chemical_potential)
    @printf(io, "  \"cutoff\": %.17g,\n", cutoff)
    println(io, "  \"route\": \"baseline single-layer linear-cooling LTRG with symmetric Trotter split\",")
    @printf(io, "  \"energy_per_site\": %.17g,\n", headline.energy_tau0)
    @printf(io, "  \"density\": %.17g,\n", headline.density_tau0)
    @printf(io, "  \"dc_convergence_delta\": %.17g,\n", dc_delta)
    println(io, "  \"tau_extrapolations\": [")
    for (index, item) in enumerate(dc_sorted)
        @printf(
            io,
            "    {\"Dc\": %d, \"energy_tau0\": %.17g, \"density_tau0\": %.17g, \"slope_tau2\": %.17g, \"fit_rms\": %.17g}%s\n",
            item.dc,
            item.energy_tau0,
            item.density_tau0,
            item.slope,
            item.fit_rms,
            index == length(dc_sorted) ? "" : ",",
        )
    end
    println(io, "  ],")
    println(io, "  \"points\": [")
    for (index, point) in enumerate(points)
        @printf(
            io,
            "    {\"tau\": %.17g, \"Dc\": %d, \"steps\": %d, \"beta_used\": %.17g, \"energy_per_site\": %.17g, \"density\": %.17g, \"free_energy_evolution_per_site\": %.17g, \"chi_a\": %d, \"chi_b\": %d, \"max_discarded\": %.17g, \"final_discarded\": %.17g, \"normalization_log_min\": %.17g, \"normalization_log_max\": %.17g}%s\n",
            point.tau,
            point.dc,
            point.steps,
            point.beta_used,
            point.energy,
            point.density,
            point.free_energy_evolution,
            point.chi_a,
            point.chi_b,
            point.max_discarded,
            point.final_discarded,
            point.normalization_log_min,
            point.normalization_log_max,
            index == length(points) ? "" : ",",
        )
    end
    println(io, "  ]")
    println(io, "}")
end

@printf(
    "FINAL L=%d beta=%.8g energy_tau0_Dc%d=%.15g density=%.12g dc_delta=%.6e output=%s\n",
    L,
    beta,
    maximum(dcs),
    headline.energy_tau0,
    headline.density_tau0,
    dc_delta,
    output_path,
)
flush(stdout)
