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
output_path = args["--output"]
grid_path = args["--grid"]
J = 1.0
h = 1.0
q = 2
p = q^2

sigma_x = [0.0 1.0; 1.0 0.0]
sigma_z = [1.0 0.0; 0.0 -1.0]
identity2 = Matrix{Float64}(I, q, q)
hbond = -J * kron(sigma_z, sigma_z) - (h / 2) * (kron(sigma_x, identity2) + kron(identity2, sigma_x))

pair_index(a, b) = b + q * (a - 1)
operator_index(ket, bra) = ket + q * (bra - 1)

function spin_gate(delta, hlocal)
    s1 = Index(q, "site=1,Spin")
    s2 = Index(q, "site=2,Spin")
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
    chi_center = length(lambda_center)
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
    discarded = norm(enlarged - U * S * V)^2 / norm(enlarged)^2
    ulink = only(commoninds(U, S))
    vlink = only(commoninds(S, V))
    chi_new = dim(ulink)
    singular_values = [real(S[ulink => n, vlink => n]) for n in 1:chi_new]
    normalization = maximum(abs, singular_values)
    lambda_new = singular_values ./ normalization
    Uarray = Array(U, left_link, pout1, ulink)
    Varray = Array(V, vlink, pout2, right_link)
    gamma1_new = Uarray ./ reshape(lambda_neighbor, chi_neighbor, 1, 1)
    gamma2_new = Varray ./ reshape(lambda_neighbor, 1, 1, chi_neighbor)
    return gamma1_new, gamma2_new, lambda_new, log(normalization), discarded
end

function scaled_power(matrix, exponent)
    n = exponent
    result = Matrix{Float64}(I, size(matrix, 1), size(matrix, 2))
    log_result = 0.0
    base_scale = maximum(abs, matrix)
    base = matrix / base_scale
    log_base = log(base_scale)
    spatial_factors = Float64[]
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

function observables(gamma_a, gamma_b, lambda_a, lambda_b, hlocal, L, lognorm_site)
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
        weight_ab = hlocal[pair_index(bra1, bra2), pair_index(ket1, ket2)]
        weight_ba = hlocal[pair_index(bra2, bra1), pair_index(ket2, ket1)]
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
    energy_ab = exp(power_ab_log - denominator_log) * tr(impurity_ab * power_ab) / denominator
    energy_ba = exp(power_ba_log - denominator_log) * tr(impurity_ba * power_ba) / denominator
    energy = real((energy_ab + energy_ba) / 2)
    logz_per_site = denominator_log / L + log(abs(denominator)) / L + lognorm_site
    free_energy = -logz_per_site / beta
    return energy, free_energy, logz_per_site, spatial_factors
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
    half_gate = supergate(spin_gate(tau / 2, hbond))
    full_gate = supergate(spin_gate(tau, hbond))
    steps = round(Int, beta / tau)
    beta_used = steps * tau
    progress_every = max(1, steps ÷ 4)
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

    energy, free_energy, logz_per_site, spatial_factors =
        observables(gamma_a, gamma_b, lambda_a, lambda_b, hbond, L, lognorm_site)
    return (
        tau=tau,
        dc=dc,
        steps=steps,
        beta_used=beta_used,
        energy=energy,
        free_energy=free_energy,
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
    "PROGRESS stage=start model=tfim-chain method=ltrg L=%d beta=%.8g taus=%s dcs=%s cutoff=%.3e\n",
    L,
    beta,
    join(taus, ","),
    join(dcs, ","),
    cutoff,
)
flush(stdout)

open(grid_path, "w") do io
    println(io, "L,beta,tau,Dc,steps,energy_per_site,free_energy_per_site,logz_per_site,chi_a,chi_b,max_discarded,final_discarded,normalization_log_min,normalization_log_max,spatial_factor_min,spatial_factor_max")
end

points = NamedTuple[]
for dc in dcs, tau in taus
    point = run_point(tau, dc)
    push!(points, point)
    open(grid_path, "a") do io
        @printf(
            io,
            "%d,%.17g,%.17g,%d,%d,%.17g,%.17g,%.17g,%d,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n",
            L,
            beta,
            point.tau,
            point.dc,
            point.steps,
            point.energy,
            point.free_energy,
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
        "PROGRESS stage=point-complete tau=%.5g Dc=%d energy=%.12g free_energy=%.12g max_discarded=%.6e\n",
        point.tau,
        point.dc,
        point.energy,
        point.free_energy,
        point.max_discarded,
    )
    flush(stdout)
end

extrapolations = NamedTuple[]
for dc in dcs
    selected = sort(filter(point -> point.dc == dc, points); by=point -> point.tau)
    x = [point.tau^2 for point in selected]
    y = [point.energy for point in selected]
    design = hcat(ones(length(x)), x)
    fit = design \ y
    residual = y - design * fit
    push!(extrapolations, (dc=dc, energy_tau0=fit[1], slope=fit[2], fit_rms=sqrt(sum(abs2, residual) / length(residual))))
end
headline = only(filter(item -> item.dc == maximum(dcs), extrapolations))
dc_sorted = sort(extrapolations; by=item -> item.dc)
dc_delta = length(dc_sorted) > 1 ? abs(dc_sorted[end].energy_tau0 - dc_sorted[end - 1].energy_tau0) : NaN

open(output_path, "w") do io
    println(io, "{")
    @printf(io, "  \"L\": %d,\n", L)
    @printf(io, "  \"beta\": %.17g,\n", beta)
    @printf(io, "  \"J\": %.17g,\n", J)
    @printf(io, "  \"h\": %.17g,\n", h)
    @printf(io, "  \"cutoff\": %.17g,\n", cutoff)
    println(io, "  \"route\": \"baseline single-layer linear-cooling LTRG with symmetric Trotter split\",")
    @printf(io, "  \"energy_per_site\": %.17g,\n", headline.energy_tau0)
    @printf(io, "  \"dc_convergence_delta\": %.17g,\n", dc_delta)
    println(io, "  \"tau_extrapolations\": [")
    for (index, item) in enumerate(dc_sorted)
        @printf(
            io,
            "    {\"Dc\": %d, \"energy_tau0\": %.17g, \"slope_tau2\": %.17g, \"fit_rms\": %.17g}%s\n",
            item.dc,
            item.energy_tau0,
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
            "    {\"tau\": %.17g, \"Dc\": %d, \"steps\": %d, \"beta_used\": %.17g, \"energy_per_site\": %.17g, \"free_energy_per_site\": %.17g, \"chi_a\": %d, \"chi_b\": %d, \"max_discarded\": %.17g, \"final_discarded\": %.17g, \"normalization_log_min\": %.17g, \"normalization_log_max\": %.17g}%s\n",
            point.tau,
            point.dc,
            point.steps,
            point.beta_used,
            point.energy,
            point.free_energy,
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
    "FINAL L=%d beta=%.8g energy_tau0_Dc%d=%.15g dc_delta=%.6e output=%s\n",
    L,
    beta,
    maximum(dcs),
    headline.energy_tau0,
    dc_delta,
    output_path,
)
flush(stdout)
