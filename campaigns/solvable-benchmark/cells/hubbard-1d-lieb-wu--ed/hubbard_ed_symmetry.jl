using Dates
using LinearAlgebra
using Printf
using XDiag

const DATE_FORMAT = dateformat"yyyy-mm-ddTHH:MM:SSZ"
const ACCEPTED_ENERGIES = Dict(
    6 => -0.6114510298121066,
    10 => -0.5834322635769236,
    12 => -0.5766961302010226,
    14 => -0.5777392217040199,
)

function progress(message)
    println("PROGRESS t=$(Dates.format(now(UTC), DATE_FORMAT)) $message")
    flush(stdout)
end

function permutation_cycle_lengths(mapping)
    seen = falses(length(mapping))
    lengths = Int[]
    for start in eachindex(mapping)
        seen[start] && continue
        site = start
        length = 0
        while !seen[site]
            seen[site] = true
            site = mapping[site]
            length += 1
        end
        push!(lengths, length)
    end
    lengths
end

function fixed_fermion_trace(mapping, nparticles)
    coefficients = zeros(BigInt, nparticles + 1)
    coefficients[1] = 1
    for cycle_length in permutation_cycle_lengths(mapping)
        next = copy(coefficients)
        sign = -(-1)^cycle_length
        for degree in 0:(nparticles - cycle_length)
            next[degree + cycle_length + 1] += sign * coefficients[degree + 1]
        end
        coefficients = next
    end
    coefficients[nparticles + 1]
end

function sector_data(L, momentum, parity)
    translations = [[mod1(site + shift, L) for site in 1:L] for shift in 0:(L - 1)]
    phase = [cis(2pi * momentum * shift / L) for shift in 0:(L - 1)]
    if parity == 0
        mappings = translations
        characters = phase
    else
        reflections = [[L + 1 - mod1(site + shift, L) for site in 1:L] for shift in 0:(L - 1)]
        mappings = [translations; reflections]
        characters = [phase; parity .* phase]
    end
    group = PermutationGroup(Permutation.(mappings))
    real_sector = all(abs(imag(character)) < 1.0e-13 for character in characters)
    representation = real_sector ? Representation(group, real.(characters)) : Representation(group, characters)
    n = L ÷ 2
    projected_trace = sum(
        conj(character) * Float64(fixed_fermion_trace(mapping, n)^2)
        for (mapping, character) in zip(mappings, characters)
    ) / length(mappings)
    abs(imag(projected_trace)) <= 1.0e-7 || error("projected dimension has an imaginary part")
    expected_dim = round(Int, real(projected_trace))
    (; group, representation, expected_dim, real_sector)
end

function hamiltonian(L, U)
    ops = OpSum()
    for site in 1:L
        ops += Op("Hop", [site, mod1(site + 1, L)])
    end
    ops += U * Op("HubbardU")
    ops
end

function build_block(L, momentum, parity)
    data = sector_data(L, momentum, parity)
    block = Electron(L, L ÷ 2, L ÷ 2, data.representation)
    block_dim = dim(block)
    progress(
        "stage=dimension L=$L momentum=$momentum parity=$parity " *
        "block_dim=$block_dim expected_dim=$(data.expected_dim)",
    )
    block_dim == data.expected_dim || error("symmetry-projected block dimension mismatch")
    (; block, data, block_dim)
end

function hermiticity_probe(ops, block, real_sector, seed)
    u = random_state(block; real=real_sector, seed=seed, normalized=true)
    v = random_state(block; real=real_sector, seed=seed + 1, normalized=true)
    Hu = apply(ops, u)
    elapsed = @elapsed Hv = apply(ops, v)
    lhs = dot(u, Hv)
    rhs = dot(Hu, v)
    error = abs(lhs - rhs) / max(abs(lhs), abs(rhs), 1.0)
    error <= 1.0e-12 || Base.error("matrix-free Hermiticity check failed")
    (; elapsed, error)
end

function validate(output)
    U = 4.0
    precision = 1.0e-12
    set_verbosity(1)
    open(output, "w") do io
        println(io, "L\tmomentum\tparity\tblock_dim\texpected_dim\te0\te0_per_site\taccepted\tabs_err\thermiticity_error\tmatvec_s")
        for L in (6, 10, 12, 14)
            ops = hamiltonian(L, U)
            progress("stage=validate_size_start L=$L term_count=$(L + 1) isreal=$(isreal(ops))")
            energies = Float64[]
            dims = Int[]
            for momentum in 0:(L - 1)
                built = build_block(L, momentum, 0)
                probe = hermiticity_probe(ops, built.block, built.data.real_sector, 1000 + 10L + momentum)
                e0 = eigval0(ops, built.block; precision=precision, max_iterations=1000, random_seed=42)
                push!(energies, e0)
                push!(dims, built.block_dim)
                progress(@sprintf("stage=translation_sector_done L=%d momentum=%d e0=%.17g", L, momentum, e0))
            end
            sum(dims) == binomial(L, L ÷ 2)^2 || error("translation sectors do not reconstruct the fixed-charge dimension")
            ground_momentum = argmin(energies) - 1
            ground_momentum in (0, L ÷ 2) || error("ground momentum is outside the parity-compatible sectors")
            parity_energies = Dict{Int, Float64}()
            parity_rows = Dict()
            for parity in (1, -1)
                built = build_block(L, ground_momentum, parity)
                probe = hermiticity_probe(ops, built.block, built.data.real_sector, 2000 + 10L + parity)
                e0 = eigval0(ops, built.block; precision=precision, max_iterations=1000, random_seed=42)
                parity_energies[parity] = e0
                parity_rows[parity] = (; built, probe, e0)
                progress(@sprintf("stage=parity_sector_done L=%d momentum=%d parity=%d e0=%.17g", L, ground_momentum, parity, e0))
            end
            chosen_parity = parity_energies[1] <= parity_energies[-1] ? 1 : -1
            row = parity_rows[chosen_parity]
            e0_per_site = row.e0 / L
            accepted = ACCEPTED_ENERGIES[L]
            abs_err = abs(e0_per_site - accepted)
            abs_err <= 1.0e-10 || error("symmetry-resolved energy does not match accepted U(1)-only result")
            @printf(
                io,
                "%d\t%d\t%d\t%d\t%d\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\n",
                L,
                ground_momentum,
                chosen_parity,
                row.built.block_dim,
                row.built.data.expected_dim,
                row.e0,
                e0_per_site,
                accepted,
                abs_err,
                row.probe.error,
                row.probe.elapsed,
            )
            flush(io)
            progress("stage=validate_size_complete L=$L momentum=$ground_momentum parity=$chosen_parity abs_err=$abs_err")
        end
    end
    progress("stage=validation_complete output=$output")
end

function scale_probe(L, momentum, parity, output)
    U = 4.0
    ops = hamiltonian(L, U)
    built = build_block(L, momentum, parity)
    vector_bytes = (built.data.real_sector ? 8 : 16) * built.block_dim
    progress(
        "stage=operator L=$L momentum=$momentum parity=$parity term_count=$(L + 1) " *
        "isreal=$(isreal(ops)) vector_bytes=$vector_bytes solver_memory_estimate_bytes=$(3vector_bytes)",
    )
    state = random_state(built.block; real=built.data.real_sector, seed=11, normalized=true)
    apply(ops, state)
    elapsed = Float64[]
    for iteration in 1:3
        push!(elapsed, @elapsed apply(ops, state))
        progress("stage=scale_apply iteration=$iteration matvec_s=$(elapsed[end])")
    end
    open(output, "w") do io
        println(io, "L\tmomentum\tparity\tblock_dim\texpected_dim\tmatvec_s\tjulia_threads\tomp_threads\tvector_bytes\tsolver_memory_estimate_bytes")
        @printf(
            io,
            "%d\t%d\t%d\t%d\t%d\t%.17g\t%d\t%s\t%d\t%d\n",
            L,
            momentum,
            parity,
            built.block_dim,
            built.data.expected_dim,
            minimum(elapsed),
            Threads.nthreads(),
            get(ENV, "OMP_NUM_THREADS", "unset"),
            vector_bytes,
            3vector_bytes,
        )
    end
    progress("stage=scale_complete output=$output")
end

function target(L, momentum, parity, output)
    U = 4.0
    precision = 1.0e-12
    max_iterations = 1000
    random_seed = 42
    ops = hamiltonian(L, U)
    built = build_block(L, momentum, parity)
    vector_bytes = (built.data.real_sector ? 8 : 16) * built.block_dim
    progress(
        "stage=operator L=$L momentum=$momentum parity=$parity term_count=$(L + 1) " *
        "isreal=$(isreal(ops)) vector_bytes=$vector_bytes solver_memory_estimate_bytes=$(3vector_bytes)",
    )
    probe = hermiticity_probe(ops, built.block, built.data.real_sector, 11)
    progress(@sprintf("stage=probe matvec_s=%.17g hermiticity_error=%.17g", probe.elapsed, probe.error))
    set_verbosity(2)
    progress("stage=lanczos_start precision=$precision max_iterations=$max_iterations random_seed=$random_seed")
    solve_wall_s = @elapsed e0, psi0 = eig0(
        ops,
        built.block;
        precision=precision,
        max_iterations=max_iterations,
        random_seed=random_seed,
    )
    progress(@sprintf("stage=lanczos_done e0=%.17g solve_wall_s=%.17g", e0, solve_wall_s))
    Hpsi = apply(ops, psi0)
    overlap = real(dot(psi0, Hpsi))
    norm_sq = real(dot(psi0, psi0))
    hpsi_norm_sq = real(dot(Hpsi, Hpsi))
    residual = sqrt(max(hpsi_norm_sq - 2 * e0 * overlap + e0^2 * norm_sq, 0.0))
    e0_per_site = e0 / L
    progress(@sprintf("stage=residual residual=%.17g e0_per_site=%.17g", residual, e0_per_site))
    open(output, "w") do io
        println(io, "L\tmomentum\tparity\tblock_dim\texpected_dim\te0\te0_per_site\tresidual\thermiticity_error\tvector_bytes\tsolver_memory_estimate_bytes\tmatvec_s\tsolve_wall_s\tprecision\tmax_iterations\trandom_seed\tjulia_threads\tomp_threads")
        @printf(
            io,
            "%d\t%d\t%d\t%d\t%d\t%.17g\t%.17g\t%.17g\t%.17g\t%d\t%d\t%.17g\t%.17g\t%.17g\t%d\t%d\t%d\t%s\n",
            L,
            momentum,
            parity,
            built.block_dim,
            built.data.expected_dim,
            e0,
            e0_per_site,
            residual,
            probe.error,
            vector_bytes,
            3vector_bytes,
            probe.elapsed,
            solve_wall_s,
            precision,
            max_iterations,
            random_seed,
            Threads.nthreads(),
            get(ENV, "OMP_NUM_THREADS", "unset"),
        )
    end
    progress("stage=target_complete output=$output")
end

mode = ARGS[1]
if mode == "validate"
    validate(ARGS[2])
elseif mode == "scale"
    scale_probe(parse(Int, ARGS[2]), parse(Int, ARGS[3]), parse(Int, ARGS[4]), ARGS[5])
elseif mode == "target"
    target(parse(Int, ARGS[2]), parse(Int, ARGS[3]), parse(Int, ARGS[4]), ARGS[5])
else
    error("unknown mode: $mode")
end
