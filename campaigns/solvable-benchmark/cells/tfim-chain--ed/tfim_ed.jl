using JSON
using LinearAlgebra
using XDiag

function trivial_dihedral_dimension(L::Int)
    rotations = sum(big(2)^gcd(L, k) for k in 0:(L - 1))
    reflections = if isodd(L)
        L * big(2)^((L + 1) ÷ 2)
    else
        (L ÷ 2) * (big(2)^(L ÷ 2 + 1) + big(2)^(L ÷ 2))
    end
    Int((rotations + reflections) ÷ (2L))
end

L = parse(Int, ARGS[1])
output_path = ARGS[2]
J = 1.0
h = 1.0
precision = 1.0e-12
max_iterations = 1000
random_seed = 42

# Trivial irrep of the dihedral group: momentum k=0 and reflection parity p=+1.
translation = Permutation(vcat(collect(2:L), [1]))
reflection = Permutation([mod1(2 - i, L) for i in 1:L])
permutations = vcat(
    [translation^k for k in 0:(L - 1)],
    [reflection * translation^k for k in 0:(L - 1)],
)
group = PermutationGroup(permutations)
representation = Representation(group)
block = Spinhalf(L, representation, "auto")

# The oracle uses Pauli matrices directly, so Matrix operators avoid an implicit
# S=σ/2 normalization conversion.
sigma_z = [1.0 0.0; 0.0 -1.0]
sigma_x = [0.0 1.0; 1.0 0.0]
ops = OpSum()
for i in 1:L
    ops += -J * Op("Matrix", [i, mod1(i + 1, L)], kron(sigma_z, sigma_z))
    ops += -h * Op("Matrix", i, sigma_x)
end

# Card-mandated pre-diagonalization diagnostics, in order.
expected_dim = trivial_dihedral_dimension(L)
block_dim = dim(block)
println("progress diagnostic=dimension L=$L block_dim=$block_dim expected_dim=$expected_dim")
flush(stdout)
block_dim == expected_dim || error("dihedral block dimension mismatch")

probe_a = random_state(block; real=true, seed=1001, normalized=true)
probe_b = random_state(block; real=true, seed=1002, normalized=true)
H_probe_a = apply(ops, probe_a)
H_probe_b = apply(ops, probe_b)
hermiticity_error = abs(
    dot(vector(probe_a), vector(H_probe_b)) -
    dot(vector(H_probe_a), vector(probe_b)),
)
println("progress diagnostic=hermiticity error=$hermiticity_error")
flush(stdout)
hermiticity_error <= 1.0e-12 || error("Hermiticity check failed")

vector_memory_bytes = 3 * 8 * block_dim
rss_bytes = Sys.maxrss()
memory_limit_bytes = 450 * 1024^3
println("progress diagnostic=memory vector_estimate_bytes=$vector_memory_bytes rss_bytes=$rss_bytes limit_bytes=$memory_limit_bytes")
flush(stdout)
max(vector_memory_bytes, rss_bytes) <= memory_limit_bytes || error("memory estimate exceeds node budget")

println("progress solver=lanczos precision=$precision max_iterations=$max_iterations random_seed=$random_seed threads=$(Threads.nthreads()) omp_threads=$(get(ENV, "OMP_NUM_THREADS", "unset")) terms=$(2L) isreal=$(isreal(ops))")
flush(stdout)
set_verbosity(2)
started = time()
e0, psi0 = eig0(
    ops,
    block;
    precision=precision,
    max_iterations=max_iterations,
    random_seed=random_seed,
)
solver_wall_s = time() - started

Hpsi0 = apply(ops, psi0)
residual = norm(vector(Hpsi0) - e0 * vector(psi0))
e0_per_site = e0 / L
println("progress complete L=$L e0_per_site=$e0_per_site residual=$residual solver_wall_s=$solver_wall_s")
flush(stdout)

open(output_path, "w") do io
    JSON.print(io, Dict(
        "L" => L,
        "J" => J,
        "h" => h,
        "boundary" => "PBC",
        "sector" => "k=0, reflection=+1",
        "block_dim" => block_dim,
        "expected_dim" => expected_dim,
        "route" => "matrix-free Lanczos ground state",
        "precision" => precision,
        "max_iterations" => max_iterations,
        "random_seed" => random_seed,
        "threads" => Threads.nthreads(),
        "omp_threads" => get(ENV, "OMP_NUM_THREADS", "unset"),
        "hermiticity_error" => hermiticity_error,
        "vector_memory_bytes" => vector_memory_bytes,
        "rss_bytes" => rss_bytes,
        "e0" => e0,
        "e0_per_site" => e0_per_site,
        "residual" => residual,
        "solver_wall_s" => solver_wall_s,
    ), 2)
    println(io)
end
