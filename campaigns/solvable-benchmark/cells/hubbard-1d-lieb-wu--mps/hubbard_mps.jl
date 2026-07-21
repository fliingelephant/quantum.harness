using LinearAlgebra
using MPSKit
using MPSKitModels
using MPSKitModels.HubbardOperators: e_number
using Printf
using Random
using Serialization
using TensorKit

WALL0 = time()  # wall-clock reference; per-iteration timing printed in PROGRESS lines

argval(flag) = (i = findfirst(==(flag), ARGS); i === nothing ? nothing : ARGS[i + 1])
D = parse(Int, argval("--D"))
output_path = argval("--output")
init_path = argval("--init")        # optional serialized InfiniteMPS to resume from
ckpt_path = argval("--checkpoint")  # optional periodic checkpoint target
t = 1.0
U = 4.0
mu = U / 2
L_cell = 2
tol = 1.0e-10
maxiter = parse(Int, get(ENV, "HUBBARD_MAXITER", "500"))
wall_budget = parse(Float64, get(ENV, "HUBBARD_WALL_BUDGET_S", "1.0e18"))
ckpt_every = 20
progress_every = 10
oracle = -0.5737293678984545

iseven(D) || error("fermion-parity virtual space requires even D")
BLAS.set_num_threads(parse(Int, get(ENV, "SLURM_CPUS_PER_TASK", "1")))
seed = 0x48554242 + D + parse(Int, get(ENV, "HUBBARD_SEED_OFFSET", "0"))
Random.seed!(seed)

println("PROGRESS stage=construct D=$D L_cell=$L_cell tol=$tol maxiter=$maxiter blas_threads=$(BLAS.get_num_threads()) wall_budget_s=$wall_budget")
flush(stdout)

# MPSKit's installed Hubbard example fixes half filling by particle-hole
# symmetry at mu=U/2. The optimized energy is E-mu*N; add mu*<n> below to
# report the oracle Hamiltonian without a chemical-potential term.
H = hubbard_model(ComplexF64, Trivial, Trivial, InfiniteChain(L_cell); t=t, U=U, mu=mu)
V = Vect[fℤ₂](0 => D ÷ 2, 1 => D ÷ 2)
resumed = init_path !== nothing && isfile(init_path)
psi = if resumed
    st = deserialize(init_path)
    dim(left_virtualspace(st, 1)) == D ||
        error("checkpoint bond dimension $(dim(left_virtualspace(st, 1))) != requested D=$D")
    println("PROGRESS stage=resume init=$init_path")
    flush(stdout)
    st
else
    InfiniteMPS(physicalspace(H), fill(V, L_cell))
end
Nop = e_number(Trivial, Trivial)

struct TimeoutGuard <: Exception end
save_state(state) = (serialize(ckpt_path * ".tmp", state); mv(ckpt_path * ".tmp", ckpt_path; force=true))

iteration_count = Ref(0)
last_state = Ref{Any}(psi)
function record_progress(iter, state, Hamiltonian, envs)
    iteration_count[] += 1
    last_state[] = state
    ckpt_path !== nothing && iteration_count[] % ckpt_every == 0 && save_state(state)
    if iteration_count[] == 1 || iteration_count[] % progress_every == 0
        grand_e = real(expectation_value(state, Hamiltonian)) / length(state)
        density = sum(real(expectation_value(state, (i,) => Nop)) for i in 1:L_cell) / L_cell
        physical_e = grand_e + mu * density
        bnorm = sqrt(sum(abs2(MPSKit.calc_galerkin(pos, state, Hamiltonian, state, envs)) for pos in 1:length(state)) / length(state))
        @printf("PROGRESS iter=%d D=%d e0=%.16e density=%.12e bnorm=%.6e wall_s=%.4f\n",
                iteration_count[], D, physical_e, density, bnorm, time() - WALL0)
        flush(stdout)
    end
    if time() - WALL0 > wall_budget
        ckpt_path !== nothing && save_state(state)
        @printf("PROGRESS stage=wall-guard iter=%d wall_s=%.1f\n", iteration_count[], time() - WALL0)
        flush(stdout)
        throw(TimeoutGuard())
    end
    return state, envs
end

t0 = time()
outcome = Ref{Any}(nothing)
try
    outcome[] = find_groundstate(
        psi,
        H,
        VUMPS(; tol=tol, maxiter=maxiter, verbosity=1, finalize=record_progress),
    )
catch err
    err isa TimeoutGuard || rethrow()
end
wall_s = time() - t0
guard_tripped = outcome[] === nothing
if guard_tripped
    psi = last_state[]
    envs = environments(psi, H)
    reported_error = -1.0
else
    psi, envs, reported_error = outcome[]
end
ckpt_path !== nothing && save_state(psi)
grand_e = real(expectation_value(psi, H)) / length(psi)
density = sum(real(expectation_value(psi, (i,) => Nop)) for i in 1:L_cell) / L_cell
e_site = grand_e + mu * density
bnorm = sqrt(sum(abs2(MPSKit.calc_galerkin(pos, psi, H, psi, envs)) for pos in 1:length(psi)) / length(psi))
rel_err = abs((e_site - oracle) / oracle)
converged = bnorm <= tol

open(output_path, "w") do io
    @printf(io, "{\n")
    @printf(io, "  \"D\": %d,\n", D)
    @printf(io, "  \"t\": %.17g,\n", t)
    @printf(io, "  \"U\": %.17g,\n", U)
    @printf(io, "  \"mu_optimization\": %.17g,\n", mu)
    @printf(io, "  \"density\": %.17g,\n", density)
    @printf(io, "  \"unit_cell\": %d,\n", L_cell)
    @printf(io, "  \"tol\": %.17g,\n", tol)
    @printf(io, "  \"maxiter\": %d,\n", maxiter)
    @printf(io, "  \"progress_every\": %d,\n", progress_every)
    @printf(io, "  \"seed\": %d,\n", seed)
    @printf(io, "  \"resumed\": %s,\n", resumed ? "true" : "false")
    @printf(io, "  \"wall_guard\": %s,\n", guard_tripped ? "true" : "false")
    @printf(io, "  \"iterations\": %d,\n", iteration_count[])
    @printf(io, "  \"grand_e_per_site\": %.17g,\n", grand_e)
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

@printf("RESULT D=%d e0=%.16e oracle=%.16e rel_err=%.6e density=%.12e bnorm=%.6e converged=%s resumed=%s wall_guard=%s wall_s=%.3f\n",
        D, e_site, oracle, rel_err, density, bnorm, string(converged), string(resumed), string(guard_tripped), wall_s)
flush(stdout)
if guard_tripped
    exit(5)
elseif !converged
    exit(3)
end
