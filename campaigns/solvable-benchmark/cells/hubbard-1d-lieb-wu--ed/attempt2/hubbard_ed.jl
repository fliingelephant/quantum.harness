using Dates
using LinearAlgebra
using Printf
using XDiag

const DATE_FORMAT = dateformat"yyyy-mm-ddTHH:MM:SSZ"

function progress(message)
    println("PROGRESS t=$(Dates.format(now(UTC), DATE_FORMAT)) $message")
    flush(stdout)
end

let
    L = parse(Int, ARGS[1])
    output = ARGS[2]
    t = 1.0
    U = 4.0
    precision = 1.0e-12
    max_iterations = 1000
    random_seed = 42

    iseven(L) || error("half-filled spin-balanced sector requires even L")
    nup = L ÷ 2
    ndn = L ÷ 2
    expected_dim_big = binomial(big(L), nup)^2
    expected_dim_big <= typemax(Int) || error("block dimension exceeds Int")
    expected_dim = Int(expected_dim_big)
    backend = "package-default"

    progress("stage=setup L=$L t=$t U=$U boundary=PBC nup=$nup ndn=$ndn backend=$backend")
    block = Electron(L, nup, ndn)
    block_dim = dim(block)
    progress("stage=dimension block_dim=$block_dim expected_dim=$expected_dim")
    block_dim == expected_dim || error("fixed-charge block dimension mismatch")

    hamiltonian = OpSum()
    for site in 1:L
        hamiltonian += t * Op("Hop", [site, mod1(site + 1, L)])
    end
    hamiltonian += U * Op("HubbardU")

    vector_bytes = 8 * block_dim
    solver_memory_estimate_bytes = 3 * vector_bytes
    progress(
        "stage=operator term_count=$(L + 1) isreal=$(isreal(hamiltonian)) " *
        "vector_bytes=$vector_bytes solver_memory_estimate_bytes=$solver_memory_estimate_bytes",
    )

    u = random_state(block; real=true, seed=11, normalized=true)
    v = random_state(block; real=true, seed=29, normalized=true)
    Hu = apply(hamiltonian, u)
    matvec_s = @elapsed Hv = apply(hamiltonian, v)
    lhs = dot(u, Hv)
    rhs = dot(Hu, v)
    hermiticity_error = abs(lhs - rhs) / max(abs(lhs), abs(rhs), 1.0)
    progress(@sprintf("stage=probe matvec_s=%.17g hermiticity_error=%.17g", matvec_s, hermiticity_error))
    hermiticity_error <= 1.0e-12 || error("matrix-free Hermiticity check failed")
    u = v = Hu = Hv = nothing
    GC.gc()

    set_verbosity(2)
    progress(
        "stage=lanczos_start precision=$precision max_iterations=$max_iterations " *
        "random_seed=$random_seed",
    )
    solve_wall_s = @elapsed e0, psi0 = eig0(
        hamiltonian,
        block;
        precision=precision,
        max_iterations=max_iterations,
        random_seed=random_seed,
    )
    progress(@sprintf("stage=lanczos_done e0=%.17g solve_wall_s=%.17g", e0, solve_wall_s))

    Hpsi = apply(hamiltonian, psi0)
    overlap = real(dot(psi0, Hpsi))
    norm_sq = real(dot(psi0, psi0))
    hpsi_norm_sq = real(dot(Hpsi, Hpsi))
    residual_sq = max(hpsi_norm_sq - 2 * e0 * overlap + e0^2 * norm_sq, 0.0)
    residual = sqrt(residual_sq)
    e0_per_site = e0 / L
    progress(@sprintf("stage=residual residual=%.17g e0_per_site=%.17g", residual, e0_per_site))

    open(output, "w") do io
        println(
            io,
            "L\tnup\tndn\tblock_dim\texpected_dim\tbackend\te0\te0_per_site\tresidual\t" *
            "hermiticity_error\tvector_bytes\tsolver_memory_estimate_bytes\tmatvec_s\t" *
            "solve_wall_s\tprecision\tmax_iterations\trandom_seed\tjulia_threads\tomp_threads",
        )
        @printf(
            io,
            "%d\t%d\t%d\t%d\t%d\t%s\t%.17g\t%.17g\t%.17g\t%.17g\t%d\t%d\t%.17g\t%.17g\t%.17g\t%d\t%d\t%d\t%s\n",
            L,
            nup,
            ndn,
            block_dim,
            expected_dim,
            backend,
            e0,
            e0_per_site,
            residual,
            hermiticity_error,
            vector_bytes,
            solver_memory_estimate_bytes,
            matvec_s,
            solve_wall_s,
            precision,
            max_iterations,
            random_seed,
            Threads.nthreads(),
            get(ENV, "OMP_NUM_THREADS", "unset"),
        )
    end
    progress("stage=complete output=$output")
end
