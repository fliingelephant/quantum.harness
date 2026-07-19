using ITensors
using LinearAlgebra
using Printf

args = Dict{String, String}()
for i in 1:2:length(ARGS)
    args[ARGS[i]] = ARGS[i + 1]
end

dc = parse(Int, args["--dc"])
max_rows = parse(Int, args["--max-rows"])
min_rows = parse(Int, get(args, "--min-rows", "32"))
side_min_rows = parse(Int, get(args, "--side-min-rows", string(min_rows)))
stable_rows = parse(Int, get(args, "--stable-rows", "8"))
fixed_point_tol = parse(Float64, get(args, "--fixed-point-tol", "1e-10"))
cutoff = parse(Float64, get(args, "--cutoff", "1e-12"))
delta_beta = parse(Float64, get(args, "--delta-beta", "5e-4"))
output_path = args["--output"]
grid_path = args["--grid"]

J = 1.0
tc = 2 / log(1 + sqrt(2.0))
beta_c = inv(tc)
q = 2
spins = [-1.0, 1.0]

function transfer_gates(beta)
    vertical = [exp(beta * J * spins[a] * spins[b]) for a in 1:q, b in 1:q]
    eig = eigen(Symmetric(vertical))
    vertical_half = eig.vectors * Diagonal(sqrt.(max.(eig.values, 0.0))) * eig.vectors'
    onsite_pair = kron(vertical_half, vertical_half)
    horizontal = Diagonal([
        exp(beta * J * spins[a] * spins[b]) for a in 1:q for b in 1:q
    ])
    even_matrix = horizontal * onsite_pair
    odd_matrix = onsite_pair * horizontal
    even_gate = zeros(Float64, q, q, q, q)
    odd_gate = zeros(Float64, q, q, q, q)
    pair_index(a, b) = b + q * (a - 1)
    for aout in 1:q, bout in 1:q, ain in 1:q, bin in 1:q
        even_gate[aout, bout, ain, bin] =
            even_matrix[pair_index(aout, bout), pair_index(ain, bin)]
        odd_gate[aout, bout, ain, bin] =
            odd_matrix[pair_index(aout, bout), pair_index(ain, bin)]
    end
    return even_gate, odd_gate
end

function absorb_projection(gamma1, gamma2, lambda_neighbor, lambda_center, gate, dc, cutoff)
    chi_neighbor = length(lambda_neighbor)
    theta = zeros(Float64, chi_neighbor, q, q, chi_neighbor)
    for p1 in 1:q, p2 in 1:q
        left = (lambda_neighbor .* gamma1[:, p1, :]) .* transpose(lambda_center)
        right = gamma2[:, p2, :] .* transpose(lambda_neighbor)
        theta[:, p1, p2, :] = left * right
    end

    left_link = Index(chi_neighbor, "Boundary,left")
    right_link = Index(chi_neighbor, "Boundary,right")
    pin1 = Index(q, "Spin,site=1,in")
    pin2 = Index(q, "Spin,site=2,in")
    pout1 = Index(q, "Spin,site=1,out")
    pout2 = Index(q, "Spin,site=2,out")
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
    gamma1_new = Array(U, left_link, pout1, ulink) ./ reshape(lambda_neighbor, chi_neighbor, 1, 1)
    gamma2_new = Array(V, vlink, pout2, right_link) ./ reshape(lambda_neighbor, 1, 1, chi_neighbor)
    return gamma1_new, gamma2_new, lambda_new, log(normalization), discarded
end

function contract_fixed_point(beta, dc, max_rows, min_rows, stable_rows, fixed_point_tol, cutoff)
    even_gate, odd_gate = transfer_gates(beta)
    gamma_a = fill(inv(sqrt(2.0)), 1, q, 1)
    gamma_b = fill(inv(sqrt(2.0)), 1, q, 1)
    lambda_a = [1.0]
    lambda_b = [1.0]
    growth_window = Float64[]
    max_discarded = 0.0
    final_discarded = 0.0
    normalization_min = Inf
    normalization_max = -Inf
    progress_every = max(1, max_rows ÷ 20)
    converged = false
    rows_used = max_rows
    growth = NaN
    residual = Inf

    for row in 1:max_rows
        gamma_a, gamma_b, lambda_b, logn_even, discarded_even =
            absorb_projection(gamma_a, gamma_b, lambda_a, lambda_b, even_gate, dc, cutoff)
        gamma_b, gamma_a, lambda_a, logn_odd, discarded_odd =
            absorb_projection(gamma_b, gamma_a, lambda_b, lambda_a, odd_gate, dc, cutoff)
        growth = 0.5 * (logn_even + logn_odd)
        push!(growth_window, growth)
        length(growth_window) > stable_rows && popfirst!(growth_window)
        residual = length(growth_window) == stable_rows ? maximum(growth_window) - minimum(growth_window) : Inf
        final_discarded = max(discarded_even, discarded_odd)
        max_discarded = max(max_discarded, final_discarded)
        normalization_min = min(normalization_min, logn_even, logn_odd)
        normalization_max = max(normalization_max, logn_even, logn_odd)
        if row == 1 || row == max_rows || row % progress_every == 0
            @printf(
                "PROGRESS beta=%.12g Dc=%d row=%d/%d chi_a=%d chi_b=%d log_growth=%.15g residual=%.6e discarded=%.6e logn=[%.6e,%.6e]\n",
                beta,
                dc,
                row,
                max_rows,
                length(lambda_a),
                length(lambda_b),
                growth,
                residual,
                final_discarded,
                logn_even,
                logn_odd,
            )
            flush(stdout)
        end
        if row >= min_rows && length(growth_window) == stable_rows && residual <= fixed_point_tol
            converged = true
            rows_used = row
            @printf(
                "PROGRESS stage=fixed-point beta=%.12g Dc=%d row=%d log_growth=%.15g residual=%.6e discarded=%.6e\n",
                beta,
                dc,
                row,
                growth,
                residual,
                final_discarded,
            )
            flush(stdout)
            break
        end
    end
    return (
        beta=beta,
        logz_per_site=growth,
        converged=converged,
        rows=rows_used,
        residual=residual,
        chi_a=length(lambda_a),
        chi_b=length(lambda_b),
        max_discarded=max_discarded,
        final_discarded=final_discarded,
        normalization_log_min=normalization_min,
        normalization_log_max=normalization_max,
    )
end

@printf(
    "PROGRESS stage=start model=ising-2d-onsager method=ltrg Dc=%d beta_c=%.15g delta_beta=%.6e max_rows=%d min_rows=%d side_min_rows=%d cutoff=%.3e\n",
    dc,
    beta_c,
    delta_beta,
    max_rows,
    min_rows,
    side_min_rows,
    cutoff,
)
flush(stdout)

points = [
    contract_fixed_point(beta_c - delta_beta, dc, max_rows, side_min_rows, stable_rows, fixed_point_tol, cutoff),
    contract_fixed_point(beta_c, dc, max_rows, min_rows, stable_rows, fixed_point_tol, cutoff),
    contract_fixed_point(beta_c + delta_beta, dc, max_rows, side_min_rows, stable_rows, fixed_point_tol, cutoff),
]

open(grid_path, "w") do io
    println(io, "beta,Dc,logz_per_site,converged,rows,residual,chi_a,chi_b,max_discarded,final_discarded,normalization_log_min,normalization_log_max")
    for point in points
        @printf(
            io,
            "%.17g,%d,%.17g,%s,%d,%.17g,%d,%d,%.17g,%.17g,%.17g,%.17g\n",
            point.beta,
            dc,
            point.logz_per_site,
            point.converged ? "true" : "false",
            point.rows,
            point.residual,
            point.chi_a,
            point.chi_b,
            point.max_discarded,
            point.final_discarded,
            point.normalization_log_min,
            point.normalization_log_max,
        )
        flush(io)
    end
end

energy = -(points[3].logz_per_site - points[1].logz_per_site) / (2 * delta_beta)
free_energy = -points[2].logz_per_site / beta_c
all_converged = all(point -> point.converged, points)

open(output_path, "w") do io
    println(io, "{")
    @printf(io, "  \"Dc\": %d,\n", dc)
    @printf(io, "  \"temperature\": %.17g,\n", tc)
    @printf(io, "  \"beta\": %.17g,\n", beta_c)
    @printf(io, "  \"delta_beta\": %.17g,\n", delta_beta)
    @printf(io, "  \"cutoff\": %.17g,\n", cutoff)
    @printf(io, "  \"max_rows\": %d,\n", max_rows)
    @printf(io, "  \"min_rows\": %d,\n", min_rows)
    @printf(io, "  \"side_min_rows\": %d,\n", side_min_rows)
    @printf(io, "  \"all_converged\": %s,\n", all_converged ? "true" : "false")
    @printf(io, "  \"internal_energy_per_site\": %.17g,\n", energy)
    @printf(io, "  \"free_energy_per_site\": %.17g,\n", free_energy)
    println(io, "  \"route\": \"baseline single-layer LTRG contraction of the exact symmetric classical row transfer network\",")
    println(io, "  \"points\": [")
    for (index, point) in enumerate(points)
        @printf(
            io,
            "    {\"beta\": %.17g, \"logz_per_site\": %.17g, \"converged\": %s, \"rows\": %d, \"residual\": %.17g, \"chi_a\": %d, \"chi_b\": %d, \"max_discarded\": %.17g, \"final_discarded\": %.17g, \"normalization_log_min\": %.17g, \"normalization_log_max\": %.17g}%s\n",
            point.beta,
            point.logz_per_site,
            point.converged ? "true" : "false",
            point.rows,
            point.residual,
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
    "FINAL Dc=%d converged=%s internal_energy_per_site=%.15g free_energy_per_site=%.15g output=%s\n",
    dc,
    all_converged,
    energy,
    free_energy,
    output_path,
)
flush(stdout)
all_converged || exit(3)
