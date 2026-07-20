using Clarabel
using Dates
using JSON
using JuMP
using LinearAlgebra
using NCTSSoS

const L = parse(Int, ENV["TFIM_L"])
const ORDER = parse(Int, ENV["TFIM_ORDER"])
const J = parse(Float64, get(ENV, "TFIM_J", "1.0"))
const H = parse(Float64, get(ENV, "TFIM_H", "1.0"))
const OUTPUT = ENV["TFIM_OUTPUT_JSON"]

started = now(UTC)
println(
    "PROGRESS phase=build route=translation size=$(L) order=$(ORDER) " *
    "julia_threads=$(Threads.nthreads()) blas_threads=$(BLAS.get_num_threads())",
)
flush(stdout)

registry, operators = create_pauli_variables(1:L)
sigma_x, _, sigma_z = operators
hamiltonian_terms = Vector{Tuple{ComplexF64,typeof(sigma_x[1])}}(undef, 2L)
for i in 1:L
    coefficient, monomial = only(terms(sigma_z[i] * sigma_z[mod1(i + 1, L)]))
    hamiltonian_terms[i] = (ComplexF64(-J) * coefficient, monomial)
    hamiltonian_terms[L + i] = (ComplexF64(-H), sigma_x[i])
end
hamiltonian = Polynomial(hamiltonian_terms)
problem = polyopt(hamiltonian, registry)
solver = optimizer_with_attributes(
    Clarabel.Optimizer,
    "verbose" => true,
    "max_iter" => 500,
    "tol_gap_abs" => 1.0e-8,
    "tol_gap_rel" => 1.0e-8,
    "tol_feas" => 1.0e-8,
)

assembly_started = time()
moment_problem, report = NCTSSoS.pauli_translation_invariant_moment_relaxation(
    problem,
    operators,
    ORDER;
    sign_symmetry = false,
)
assembly_s = time() - assembly_started
maximum(report.psd_block_sizes) < 1_000_000 ||
    error("structure reduction failed: maximum PSD block reached $(maximum(report.psd_block_sizes))")
println(
    "PROGRESS phase=assembled route=translation size=$(L) order=$(ORDER) " *
    "basis=$(report.basis_size) orbit_basis=$(report.orbit_basis_size) " *
    "blocks=$(length(report.psd_block_sizes)) max_block=$(maximum(report.psd_block_sizes)) " *
    "assembly_s=$(assembly_s)",
)
flush(stdout)

solve_started = time()
result = NCTSSoS.solve_sdp(moment_problem, solver; dualize = true)
solve_wall_s = time() - solve_started
termination = string(JuMP.termination_status(result.model))
primal = string(JuMP.primal_status(result.model))
dual = string(JuMP.dual_status(result.model))
energy_lower_bound = Float64(real(result.objective))
energy_lower_bound_per_site = energy_lower_bound / L
println(
    "PROGRESS phase=solved route=translation size=$(L) order=$(ORDER) " *
    "status=$(termination) e_lb_per_site=$(energy_lower_bound_per_site) " *
    "solve_wall_s=$(solve_wall_s)",
)
flush(stdout)

payload = Dict(
    "status" => termination == "OPTIMAL" ? "ok" : "failed",
    "cell" => "tfim-chain--polyopt",
    "size" => L,
    "order" => ORDER,
    "refinements" => 0,
    "J" => J,
    "h" => H,
    "boundary" => "PBC",
    "operator_convention" => "Pauli",
    "algorithm" => "translation-invariant Pauli moment-SOHS dual",
    "solver" => "Clarabel",
    "termination_status" => termination,
    "primal_status" => primal,
    "dual_status" => dual,
    "raw_status" => JuMP.raw_status(result.model),
    "relative_gap" => try JuMP.relative_gap(result.model) catch; nothing end,
    "objective_bound" => try JuMP.objective_bound(result.model) catch; nothing end,
    "energy_lower_bound" => energy_lower_bound,
    "energy_lower_bound_per_site" => energy_lower_bound_per_site,
    "objective_history" => [energy_lower_bound],
    "moment_matrix_block_count" => length(report.psd_block_sizes),
    "moment_matrix_max_block" => maximum(report.psd_block_sizes),
    "moment_matrix_size_histogram" => Dict(
        string(size) => count(==(size), report.psd_block_sizes)
        for size in unique(report.psd_block_sizes)
    ),
    "n_unique_moment_matrix_elements" => report.n_unique_moment_matrix_elements,
    "basis_size" => report.basis_size,
    "orbit_basis_size" => report.orbit_basis_size,
    "momentum_sector_count" => length(report.momentum_sectors),
    "assembly_s" => assembly_s,
    "solve_wall_s" => solve_wall_s,
    "solver_time_s" => try JuMP.solve_time(result.model) catch; nothing end,
    "dualized" => true,
    "symmetry_reduction" => "translation momentum sectors",
    "sign_symmetry" => false,
    "julia_threads" => Threads.nthreads(),
    "blas_threads" => BLAS.get_num_threads(),
    "julia_version" => string(VERSION),
    "nctssos_version" => string(Base.pkgversion(NCTSSoS)),
    "clarabel_version" => string(Base.pkgversion(Clarabel)),
    "slurm_job" => parse(Int, ENV["SLURM_JOB_ID"]),
    "partition" => ENV["SLURM_JOB_PARTITION"],
    "cpus" => parse(Int, ENV["SLURM_CPUS_PER_TASK"]),
    "node" => ENV["SLURMD_NODENAME"],
    "started" => Dates.format(started, dateformat"yyyy-mm-ddTHH:MM:SS.sssZ"),
    "ended" => Dates.format(now(UTC), dateformat"yyyy-mm-ddTHH:MM:SS.sssZ"),
)
open(OUTPUT, "w") do io
    JSON.print(io, payload, 2)
    println(io)
end
println("PROGRESS phase=manifest path=$(OUTPUT) status=$(payload["status"])")
flush(stdout)
