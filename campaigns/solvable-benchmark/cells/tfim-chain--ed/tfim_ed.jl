using Dates
using LinearAlgebra
using Printf
using XDiag

const L = parse(Int, ARGS[1])
const OUTPUT = ARGS[2]
const J = 1.0
const h = 1.0
const PRECISION = 1.0e-12
const MAX_ITERATIONS = 1000
const RANDOM_SEED = 42
const DATE_FORMAT = dateformat"yyyy-mm-ddTHH:MM:SSZ"

function progress(message)
    println("PROGRESS t=$(Dates.format(now(UTC), DATE_FORMAT)) $message")
    flush(stdout)
end

L >= 2 || error("L must be at least 2")
progress("stage=setup L=$L J=$J h=$h boundary=PBC sector=k0")

translation = Permutation([collect(2:L); 1])
group = PermutationGroup([translation^r for r in 0:(L - 1)])
representation = Representation(group)
block = Spinhalf(L, representation; backend="auto")

# Burnside count of binary necklaces: exact dimension of the k=0 translation block.
expected_dim_big = sum(big(2)^gcd(L, r) for r in 0:(L - 1)) ÷ L
expected_dim_big <= typemax(Int) || error("block dimension exceeds Int")
expected_dim = Int(expected_dim_big)
block_dim = dim(block)
progress("stage=dimension block_dim=$block_dim expected_dim=$expected_dim")
block_dim == expected_dim || error("translation-block dimension mismatch")

sx = [0.0 1.0; 1.0 0.0]
sz = [1.0 0.0; 0.0 -1.0]
zz = kron(sz, sz)
hamiltonian = OpSum()
for site in 1:L
    global hamiltonian += -J * Op("Matrix", [site, mod1(site + 1, L)], zz)
    global hamiltonian += -h * Op("Matrix", site, sx)
end

vector_bytes = 8 * block_dim
solver_memory_estimate_bytes = 3 * vector_bytes
progress("stage=operator term_count=$(2 * L) isreal=$(isreal(hamiltonian)) vector_bytes=$vector_bytes solver_memory_estimate_bytes=$solver_memory_estimate_bytes")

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
progress("stage=lanczos_start precision=$PRECISION max_iterations=$MAX_ITERATIONS random_seed=$RANDOM_SEED")
solve_wall_s = @elapsed e0, psi0 = eig0(
    hamiltonian,
    block;
    precision=PRECISION,
    max_iterations=MAX_ITERATIONS,
    random_seed=RANDOM_SEED,
)
progress(@sprintf("stage=lanczos_done e0=%.17g solve_wall_s=%.17g", e0, solve_wall_s))

Hpsi = apply(hamiltonian, psi0)
residual = norm(vector(Hpsi) - e0 * vector(psi0))
e0_per_site = e0 / L
progress(@sprintf("stage=residual residual=%.17g e0_per_site=%.17g", residual, e0_per_site))
residual <= 1.0e-9 || error("ground-state residual exceeds 1e-9")

open(OUTPUT, "w") do io
    println(io, "L\tblock_dim\texpected_dim\te0\te0_per_site\tresidual\thermiticity_error\tvector_bytes\tsolver_memory_estimate_bytes\tmatvec_s\tsolve_wall_s\tprecision\tmax_iterations\trandom_seed\tthreads")
    @printf(
        io,
        "%d\t%d\t%d\t%.17g\t%.17g\t%.17g\t%.17g\t%d\t%d\t%.17g\t%.17g\t%.17g\t%d\t%d\t%d\n",
        L,
        block_dim,
        expected_dim,
        e0,
        e0_per_site,
        residual,
        hermiticity_error,
        vector_bytes,
        solver_memory_estimate_bytes,
        matvec_s,
        solve_wall_s,
        PRECISION,
        MAX_ITERATIONS,
        RANDOM_SEED,
        Threads.nthreads(),
    )
end
progress("stage=complete output=$OUTPUT")
