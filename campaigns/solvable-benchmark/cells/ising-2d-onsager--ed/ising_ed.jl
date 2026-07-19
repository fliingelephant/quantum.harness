using Dates
using LinearAlgebra
using Printf
using XDiag

const L = parse(Int, ARGS[1])
const TEMPERATURE = parse(Float64, ARGS[2])
const ORACLE_LOGZ = parse(Float64, ARGS[3])
const ORACLE_INTERNAL_ENERGY = parse(Float64, ARGS[4])
const OUTPUT = ARGS[5]
const J = 1.0
const N = L * L
const BETA = inv(TEMPERATURE)
const TERM_COUNT = 2 * N
const DATE_FORMAT = dateformat"yyyy-mm-ddTHH:MM:SSZ"
const MEMORY_LIMIT_BYTES = parse(Int, get(ENV, "ED_MEMORY_LIMIT_BYTES", "450000000000"))

function progress(message)
    println("PROGRESS t=$(Dates.format(now(UTC), DATE_FORMAT)) $message")
    flush(stdout)
end

site(x, y) = x + L * (y - 1)

function main()
    L >= 2 || error("L must be at least 2")
    progress("stage=setup L=$L N=$N J=$J T=$TEMPERATURE boundary=PBC route=dense_full_ED sectors=all_nup")

    hamiltonian = OpSum()
    for y in 1:L, x in 1:L
        i = site(x, y)
        hamiltonian += -4.0 * J * Op("SzSz", [i, site(mod1(x + 1, L), y)])
        hamiltonian += -4.0 * J * Op("SzSz", [i, site(x, mod1(y + 1, L))])
    end
    progress("stage=operator term_count=$TERM_COUNT isreal=$(isreal(hamiltonian)) spin_mapping=s_equals_2Sz")

    energies = Float64[]
    max_block_dim = 0
    max_hermiticity_error = 0.0
    max_dense_memory_estimate_bytes = 0
    matrix_wall_s = 0.0
    eigensolve_wall_s = 0.0

    for nup in 0:N
    expected_big = binomial(big(N), nup)
    expected_big <= typemax(Int) || error("sector dimension exceeds Int")
    expected_dim = Int(expected_big)
    block = Spinhalf(N, nup)
    block_dim = dim(block)
    progress("stage=sector_dimension nup=$nup block_dim=$block_dim expected_dim=$expected_dim")
    block_dim == expected_dim || error("nup=$nup block dimension mismatch")

    dense_memory_estimate_bytes = 16 * block_dim * block_dim
    dense_memory_estimate_bytes <= MEMORY_LIMIT_BYTES || error(
        "nup=$nup dense matrix plus eigenvectors requires $dense_memory_estimate_bytes bytes, above $MEMORY_LIMIT_BYTES"
    )

    build_s = @elapsed H = Matrix(matrix(hamiltonian, block))
    symmetric = issymmetric(H)
    hermiticity_error = symmetric ? 0.0 : maximum(abs(H[i, j] - H[j, i]) for i in axes(H, 1), j in axes(H, 2))
    progress(@sprintf("stage=hermiticity nup=%d error=%.17g", nup, hermiticity_error))
    symmetric || error("nup=$nup dense Hermiticity check failed")
    progress("stage=memory nup=$nup matrix_bytes=$(sizeof(H)) dense_memory_estimate_bytes=$dense_memory_estimate_bytes")

    solve_s = @elapsed decomposition = eigen!(Symmetric(H))
    append!(energies, decomposition.values)
    progress(@sprintf("stage=sector_complete nup=%d build_wall_s=%.17g eigensolve_wall_s=%.17g e_min=%.17g e_max=%.17g", nup, build_s, solve_s, first(decomposition.values), last(decomposition.values)))

    max_block_dim = max(max_block_dim, block_dim)
    max_hermiticity_error = max(max_hermiticity_error, hermiticity_error)
    max_dense_memory_estimate_bytes = max(max_dense_memory_estimate_bytes, dense_memory_estimate_bytes)
    matrix_wall_s += build_s
    eigensolve_wall_s += solve_s
    end

    full_dim_big = big(2)^N
    full_dim_big <= typemax(Int) || error("full Hilbert-space dimension exceeds Int")
    full_dim = Int(full_dim_big)
    length(energies) == full_dim || error("summed sector spectra have $(length(energies)) states, expected $full_dim")
    progress("stage=spectrum_complete states=$(length(energies)) expected_states=$full_dim")

    emin = minimum(energies)
    weights = exp.(-BETA .* (energies .- emin))
    shifted_partition = sum(weights)
    logz = -BETA * emin + log(shifted_partition)
    internal_energy_per_site = sum(energies .* weights) / (shifted_partition * N)
    logz_rel_err = abs(logz - ORACLE_LOGZ) / abs(ORACLE_LOGZ)
    internal_energy_rel_err = abs(internal_energy_per_site - ORACLE_INTERNAL_ENERGY) / abs(ORACLE_INTERNAL_ENERGY)
    progress(@sprintf("stage=observable logZ=%.17g oracle_logZ=%.17g logZ_rel_err=%.17g internal_energy_per_site=%.17g oracle_internal_energy=%.17g internal_energy_rel_err=%.17g", logz, ORACLE_LOGZ, logz_rel_err, internal_energy_per_site, ORACLE_INTERNAL_ENERGY, internal_energy_rel_err))
    logz_rel_err <= 1.0e-8 || error("finite-torus logZ failed the oracle tolerance")

    open(OUTPUT, "w") do io
    println(io, "L\tN\tT\tfull_dim\tmax_block_dim\tlogZ\toracle_logZ\tlogZ_rel_err\tinternal_energy_per_site\toracle_internal_energy\tinternal_energy_rel_err\thermiticity_error\tmax_dense_memory_estimate_bytes\tmatrix_wall_s\teigensolve_wall_s\tthreads")
    @printf(
        io,
        "%d\t%d\t%.17g\t%d\t%d\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%d\t%.17g\t%.17g\t%d\n",
        L,
        N,
        TEMPERATURE,
        full_dim,
        max_block_dim,
        logz,
        ORACLE_LOGZ,
        logz_rel_err,
        internal_energy_per_site,
        ORACLE_INTERNAL_ENERGY,
        internal_energy_rel_err,
        max_hermiticity_error,
        max_dense_memory_estimate_bytes,
        matrix_wall_s,
        eigensolve_wall_s,
        Threads.nthreads(),
    )
    end
    progress("stage=complete output=$OUTPUT")
end

main()
