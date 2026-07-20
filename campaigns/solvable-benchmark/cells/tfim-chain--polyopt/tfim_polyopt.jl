using Clarabel
using Dates
using JSON
using JuMP
using LinearAlgebra
using NCTSSoS

const L = parse(Int, ENV["TFIM_L"])
const ORDER = parse(Int, ENV["TFIM_ORDER"])
const REFINEMENTS = parse(Int, get(ENV, "TFIM_REFINEMENTS", "2"))
const J = parse(Float64, get(ENV, "TFIM_J", "1.0"))
const H = parse(Float64, get(ENV, "TFIM_H", "1.0"))
const OUTPUT = ENV["TFIM_OUTPUT_JSON"]

started = now(UTC)
println("PROGRESS phase=build size=$(L) order=$(ORDER) J=$(J) h=$(H)")
flush(stdout)

registry, (sigma_x, _, sigma_z) = create_pauli_variables(1:L)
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
config = SolverConfig(
    optimizer = solver,
    order = ORDER,
    cs_algo = MF(),
    ts_algo = MMD(),
)

assembly_started = time()
sparsity = compute_sparsity(problem, config)
assembly_s = time() - assembly_started
cliques = sparsity.corr_sparsity.cliques
basis_sizes = length.(sparsity.corr_sparsity.clq_mom_mtx_bases)
maximum(basis_sizes) < 1_000_000 || error("structure reduction failed: pre-solve basis block reached $(maximum(basis_sizes))")
basis_size_histogram = Dict(string(size) => count(==(size), basis_sizes) for size in unique(basis_sizes))
clique_sizes = length.(cliques)
clique_size_histogram = Dict(string(size) => count(==(size), clique_sizes) for size in unique(clique_sizes))
println(
    "PROGRESS phase=assembled size=$(L) order=$(ORDER) cliques=$(length(cliques)) " *
    "max_basis=$(maximum(basis_sizes)) basis_hist=$(basis_size_histogram) assembly_s=$(assembly_s)",
)
flush(stdout)

relaxation_started = time()
moment_problem = NCTSSoS.moment_relax(
    problem,
    sparsity.corr_sparsity,
    sparsity.cliques_term_sparsities,
)
relaxation_build_s = time() - relaxation_started
solve_started = time()
raw_result = NCTSSoS.solve_sdp(moment_problem, solver; dualize = true)
result = NCTSSoS.PolyOptResult(
    raw_result.objective,
    sparsity,
    raw_result.model,
    raw_result.n_unique_elements,
)
objective_history = [Float64(real(result.objective))]
for refinement in 1:REFINEMENTS
    global result = cs_nctssos_higher(problem, result, config; dualize = true)
    push!(objective_history, Float64(real(result.objective)))
    println(
        "PROGRESS phase=refined size=$(L) order=$(ORDER) refinement=$(refinement)/$(REFINEMENTS) " *
        "e_lb_per_site=$(objective_history[end] / L)",
    )
    flush(stdout)
end
solve_wall_s = time() - solve_started
termination = string(JuMP.termination_status(result.model))
primal = string(JuMP.primal_status(result.model))
dual = string(JuMP.dual_status(result.model))
raw_status_value = JuMP.raw_status(result.model)
relative_gap_value = try
    JuMP.relative_gap(result.model)
catch
    nothing
end
solver_time_s = try
    JuMP.solve_time(result.model)
catch
    nothing
end
objective_bound_value = try
    JuMP.objective_bound(result.model)
catch
    nothing
end
energy_lower_bound = Float64(real(result.objective))
energy_lower_bound_per_site = energy_lower_bound / L
moment_blocks = reduce(vcat, result.moment_matrix_sizes; init = Int[])
moment_block_histogram = Dict(string(size) => count(==(size), moment_blocks) for size in unique(moment_blocks))

println(
    "PROGRESS phase=solved size=$(L) order=$(ORDER) status=$(termination) " *
    "e_lb_per_site=$(energy_lower_bound_per_site) relative_gap=$(relative_gap_value) " *
    "solve_wall_s=$(solve_wall_s)",
)
flush(stdout)

payload = Dict(
    "status" => termination == "OPTIMAL" ? "ok" : "failed",
    "cell" => "tfim-chain--polyopt",
    "size" => L,
    "order" => ORDER,
    "refinements" => REFINEMENTS,
    "J" => J,
    "h" => H,
    "boundary" => "PBC",
    "operator_convention" => "Pauli",
    "algorithm" => "moment-SOHS dual with correlative and term sparsity",
    "solver" => "Clarabel",
    "termination_status" => termination,
    "primal_status" => primal,
    "dual_status" => dual,
    "raw_status" => raw_status_value,
    "relative_gap" => relative_gap_value,
    "objective_bound" => objective_bound_value,
    "energy_lower_bound" => energy_lower_bound,
    "energy_lower_bound_per_site" => energy_lower_bound_per_site,
    "objective_history" => objective_history,
    "moment_matrix_block_count" => length(moment_blocks),
    "moment_matrix_max_block" => maximum(moment_blocks),
    "moment_matrix_size_histogram" => moment_block_histogram,
    "n_unique_moment_matrix_elements" => result.n_unique_moment_matrix_elements,
    "clique_count" => length(cliques),
    "clique_size_histogram" => clique_size_histogram,
    "moment_basis_size_histogram" => basis_size_histogram,
    "assembly_s" => assembly_s,
    "relaxation_build_s" => relaxation_build_s,
    "solve_wall_s" => solve_wall_s,
    "solver_time_s" => solver_time_s,
    "dualized" => true,
    "cs_algo" => "MF",
    "ts_algo" => "MMD",
    "symmetry_reduction" => false,
    "kernel_fusion" => "reuse compute_sparsity output in moment_relax",
    "julia_threads" => Threads.nthreads(),
    "blas_threads" => BLAS.get_num_threads(),
    "clarabel_tolerances" => Dict(
        "tol_gap_abs" => 1.0e-8,
        "tol_gap_rel" => 1.0e-8,
        "tol_feas" => 1.0e-8,
        "max_iter" => 500,
    ),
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
