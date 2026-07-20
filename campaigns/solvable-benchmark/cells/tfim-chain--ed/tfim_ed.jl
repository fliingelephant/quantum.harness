using Dates
using LinearAlgebra
using Printf
using Statistics
using XDiag

const L = parse(Int, ARGS[1])
const OUTPUT = ARGS[2]
const MODE = length(ARGS) >= 3 ? ARGS[3] : "solve"
const PROBE_REPEATS = length(ARGS) >= 4 ? parse(Int, ARGS[4]) : 1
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

L >= 4 && iseven(L) || error("L must be even and at least 4")
MODE in ("solve", "probe") || error("mode must be solve or probe")
PROBE_REPEATS >= 1 || error("probe repeats must be positive")
progress("stage=setup L=$L J=$J h=$h boundary=PBC sector=k0_reflection_even internal_z2=unresolved mode=$MODE")

translation = Permutation([collect(2:L); 1])
reflection = Permutation([1; collect(L:-1:2)])
permutations = [translation^r for r in 0:(L - 1)]
append!(permutations, [reflection * translation^r for r in 0:(L - 1)])
group = PermutationGroup(permutations)
representation = Representation(group)
block = Spinhalf(L, representation; backend="auto")

rotation_fixed = sum(big(2)^gcd(L, r) for r in 0:(L - 1))
reflection_fixed = (L ÷ 2) * big(2)^(L ÷ 2 + 1) + (L ÷ 2) * big(2)^(L ÷ 2)
expected_dim_big = (rotation_fixed + reflection_fixed) ÷ (2L)
expected_dim_big <= typemax(Int) || error("block dimension exceeds Int")
expected_dim = Int(expected_dim_big)
block_dim = dim(block)
progress("stage=dimension group_order=$(2L) block_dim=$block_dim expected_dim=$expected_dim")
block_dim == expected_dim || error("dihedral-block dimension mismatch")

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
progress("stage=operator term_count=$(2L) isreal=$(isreal(hamiltonian)) vector_bytes=$vector_bytes solver_memory_estimate_bytes=$solver_memory_estimate_bytes")

u = random_state(block; real=true, seed=11, normalized=true)
v = random_state(block; real=true, seed=29, normalized=true)
Hu = apply(hamiltonian, u)
matvec_times = Float64[]
Hv = nothing
for probe in 1:PROBE_REPEATS
    elapsed = @elapsed global Hv = apply(hamiltonian, v)
    push!(matvec_times, elapsed)
    progress(@sprintf("stage=matvec probe=%d repeats=%d matvec_s=%.17g", probe, PROBE_REPEATS, elapsed))
end
lhs = dot(u, Hv)
rhs = dot(Hu, v)
hermiticity_error = abs(lhs - rhs) / max(abs(lhs), abs(rhs), 1.0)
matvec_s = median(matvec_times)
progress(@sprintf("stage=hermiticity matvec_median_s=%.17g hermiticity_error=%.17g", matvec_s, hermiticity_error))
hermiticity_error <= 1.0e-12 || error("matrix-free Hermiticity check failed")
u = v = Hu = Hv = nothing
GC.gc()

e0 = NaN
e0_per_site = NaN
solve_wall_s = 0.0
if MODE == "solve"
    set_verbosity(2)
    progress("stage=lanczos_start precision=$PRECISION max_iterations=$MAX_ITERATIONS random_seed=$RANDOM_SEED")
    solve_wall_s = @elapsed global e0 = eigval0(
        hamiltonian,
        block;
        precision=PRECISION,
        max_iterations=MAX_ITERATIONS,
        random_seed=RANDOM_SEED,
    )
    e0_per_site = e0 / L
    progress(@sprintf("stage=lanczos_done e0=%.17g e0_per_site=%.17g solve_wall_s=%.17g", e0, e0_per_site, solve_wall_s))
end

open(OUTPUT, "w") do io
    println(io, "L\tmode\tblock_dim\texpected_dim\tgroup_order\te0\te0_per_site\thermiticity_error\tvector_bytes\tsolver_memory_estimate_bytes\tmatvec_s\tsolve_wall_s\tprecision\tmax_iterations\trandom_seed\tthreads")
    @printf(
        io,
        "%d\t%s\t%d\t%d\t%d\t%.17g\t%.17g\t%.17g\t%d\t%d\t%.17g\t%.17g\t%.17g\t%d\t%d\t%d\n",
        L,
        MODE,
        block_dim,
        expected_dim,
        2L,
        e0,
        e0_per_site,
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
