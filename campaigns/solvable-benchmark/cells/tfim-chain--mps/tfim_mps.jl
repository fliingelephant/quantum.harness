using LinearAlgebra
using MPSKit
using MPSKitModels
using Printf
using Random
using TensorKit

D = parse(Int, ARGS[findfirst(==("--D"), ARGS) + 1])
output_path = ARGS[findfirst(==("--output"), ARGS) + 1]
J = 1.0
h = 1.0
L_cell = 1
tol = 1.0e-10
maxiter = 500

BLAS.set_num_threads(parse(Int, get(ENV, "SLURM_CPUS_PER_TASK", "1")))
seed = 0x5446494d + D + parse(Int, get(ENV, "TFIM_SEED_OFFSET", "0"))
Random.seed!(seed)

println("PROGRESS stage=construct D=$D L_cell=$L_cell tol=$tol maxiter=$maxiter blas_threads=$(BLAS.get_num_threads())")
flush(stdout)

# MPSKitModels uses g for the transverse field. Its TFIM is unitarily
# equivalent to the oracle's z-coupling/x-field orientation and uses Pauli
# operators, so J=g=1 has the oracle energy -4/pi.
H = transverse_field_ising(ComplexF64, Trivial, InfiniteChain(L_cell); J=J, g=h)
psi = InfiniteMPS(
    [physicalspace(H, i) for i in 1:L_cell],
    fill(ComplexSpace(D), L_cell),
)

iteration_count = Ref(0)
function record_progress(iter, state, Hamiltonian, envs)
    iteration_count[] += 1
    if iteration_count[] == 1 || iseven(iteration_count[])
        e_site = real(expectation_value(state, Hamiltonian)) / length(state)
        bnorm = sqrt(sum(abs2(MPSKit.calc_galerkin(pos, state, Hamiltonian, state, envs)) for pos in 1:length(state)) / length(state))
        @printf("PROGRESS iter=%d D=%d e0=%.16e bnorm=%.6e\n", iteration_count[], D, e_site, bnorm)
        flush(stdout)
    end
    return state, envs
end

t0 = time()
psi, envs, reported_error = find_groundstate(
    psi,
    H,
    VUMPS(; tol=tol, maxiter=maxiter, verbosity=1, finalize=record_progress),
)
wall_s = time() - t0
e_site = real(expectation_value(psi, H)) / length(psi)
bnorm = sqrt(sum(abs2(MPSKit.calc_galerkin(pos, psi, H, psi, envs)) for pos in 1:length(psi)) / length(psi))
oracle = -4 / pi
rel_err = abs((e_site - oracle) / oracle)
converged = bnorm <= tol

open(output_path, "w") do io
    @printf(io, "{\n")
    @printf(io, "  \"D\": %d,\n", D)
    @printf(io, "  \"J\": %.17g,\n", J)
    @printf(io, "  \"h\": %.17g,\n", h)
    @printf(io, "  \"unit_cell\": %d,\n", L_cell)
    @printf(io, "  \"tol\": %.17g,\n", tol)
    @printf(io, "  \"maxiter\": %d,\n", maxiter)
    @printf(io, "  \"seed\": %d,\n", seed)
    @printf(io, "  \"iterations\": %d,\n", iteration_count[])
    @printf(io, "  \"e0_per_site\": %.17g,\n", e_site)
    @printf(io, "  \"oracle\": %.17g,\n", oracle)
    @printf(io, "  \"rel_err\": %.17g,\n", rel_err)
    @printf(io, "  \"bnorm\": %.17g,\n", bnorm)
    @printf(io, "  \"reported_error\": %.17g,\n", Float64(real(reported_error)))
    @printf(io, "  \"converged\": %s,\n", converged ? "true" : "false")
    @printf(io, "  \"wall_s_physics\": %.9g,\n", wall_s)
    @printf(io, "  \"julia_threads\": %d,\n", Threads.nthreads())
    @printf(io, "  \"blas_threads\": %d\n", BLAS.get_num_threads())
    @printf(io, "}\n")
end

@printf("RESULT D=%d e0=%.16e oracle=%.16e rel_err=%.6e bnorm=%.6e converged=%s wall_s=%.3f\n",
        D, e_site, oracle, rel_err, bnorm, string(converged), wall_s)
flush(stdout)
converged || exit(3)
