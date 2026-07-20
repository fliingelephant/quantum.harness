# hubbard_polyopt.jl — certified lower bound on the ground-state energy per site
# of the 1D half-filled Hubbard chain (Lieb–Wu) via the moment-SOHS (NPA) hierarchy.
#
# Method: /method-polyopt -> /using-nctssos (fermionic CAR algebra, Clarabel SDP).
# Model : H = -t Σ_{i,σ}(c†_{iσ}c_{i+1σ}+h.c.) + U Σ_i n_{i↑}n_{i↓}, PBC, t=1, half filling.
#
# Half-filling without a sparsity-breaking global particle-number constraint:
# solve the particle-hole-SYMMETRIC form
#     H_phs = -t Σ hop + U Σ_i (n_{i↑}-1/2)(n_{i↓}-1/2)
# whose UNCONSTRAINED global ground state is at half filling (Lieb 1989: for the
# bipartite repulsive Hubbard model the p-h symmetric point sits in the Mott gap,
# so E(filling) is minimised at half). The relaxation therefore lower-bounds the
# half-filled energy of H_phs. Convert to the oracle's (unshifted) convention with
#     e0_oracle = E_phs/L + U/4      (exact operator identity on the half-filled sector)
# so  e0_lb := objective/L + U/4  is a rigorous lower bound on the oracle e0(U).
#
# Fermionic modes: 2L total. Site i, spin ↑ -> mode i ; spin ↓ -> mode L+i
# (mirrors the oracle's two-species Jordan–Wigner ordering exactly).

using Clarabel
using Dates
using JSON
using JuMP
using NCTSSoS

const L        = parse(Int,     ENV["HUBBARD_L"])
const U        = parse(Float64, ENV["HUBBARD_U"])
const T        = parse(Float64, get(ENV, "HUBBARD_T", "1.0"))
const ORDER    = parse(Int,     get(ENV, "HUBBARD_ORDER", "2"))
const REFINE   = parse(Int,     get(ENV, "HUBBARD_REFINEMENTS", "0"))
const CS       = get(ENV, "HUBBARD_CS", "MF")     # MF | MMD | none
const TS       = get(ENV, "HUBBARD_TS", "MMD")    # MMD | MF | none
const ORACLE   = parse(Float64, get(ENV, "HUBBARD_ORACLE_E0", "NaN"))   # thermodynamic e0(U)
const ORACLE_ED= parse(Float64, get(ENV, "HUBBARD_ORACLE_ED", "NaN"))   # finite-L ED e/site (validation)
const OUTPUT   = ENV["HUBBARD_OUTPUT_JSON"]

elim(name) = name == "MF"  ? MF()  :
             name == "MMD" ? MMD() :
             name == "none" ? NoElimination() : error("unknown elimination $name")

started = now(UTC)
println("PROGRESS phase=build size=$(L) modes=$(2L) order=$(ORDER) U=$(U) t=$(T) cs=$(CS) ts=$(TS) refine=$(REFINE)")
flush(stdout)

# ---- fermionic variables: modes 1..L = spin↑ , modes L+1..2L = spin↓ ----
build_started = time()
registry, (c, cdag) = create_fermionic_variables(1:2L)
up(i) = i
dn(i) = L + i

t  = ComplexF64(T)
Uc = ComplexF64(U)
half = ComplexF64(0.5)

# Hamiltonian construction. Materialise each sum into a Vector so Julia's `sum`
# uses pairwise (tree) reduction — O(L log L) — instead of the O(L^2) left-fold a
# generator gives: polynomial `+` costs O(current #terms), so folding L summands
# serially is quadratic. That untimed fold (between phase=build and phase=assembled)
# is what stalled the earlier L=32768 run past its walltime; the SDP itself is O(L).
# hopping over both spin blocks (offset s = 0 for ↑, L for ↓); PBC bond (i, i+1 mod L)
hop = sum([
    -t * (cdag[i+s] * c[mod1(i + 1, L) + s] + cdag[mod1(i + 1, L) + s] * c[i+s])
    for i in 1:L for s in (0, L)
])
Id = one(hop)
# particle-hole-symmetric on-site interaction  U (n↑-1/2)(n↓-1/2)
inter = sum([
    Uc * (cdag[up(i)] * c[up(i)] - half * Id) * (cdag[dn(i)] * c[dn(i)] - half * Id)
    for i in 1:L
])
hamiltonian = hop + inter
ham_build_s = time() - build_started
println("PROGRESS phase=ham-built size=$(L) ham_build_s=$(round(ham_build_s, digits=2))")
flush(stdout)

polyopt_started = time()
problem = polyopt(hamiltonian, registry)
polyopt_s = time() - polyopt_started
println("PROGRESS phase=polyopt-built size=$(L) polyopt_s=$(round(polyopt_s, digits=2))")
flush(stdout)

solver = optimizer_with_attributes(
    Clarabel.Optimizer,
    "verbose"     => true,
    "max_iter"    => 2000,
    "tol_gap_abs" => 1.0e-8,
    "tol_gap_rel" => 1.0e-8,
    "tol_feas"    => 1.0e-8,
)
config = SolverConfig(
    optimizer = solver,
    order     = ORDER,
    cs_algo   = elim(CS),
    ts_algo   = elim(TS),
)

# ---- assemble (size the SDP before solving) ----
assembly_started = time()
sparsity = compute_sparsity(problem, config)
assembly_s = time() - assembly_started
basis_sizes = length.(sparsity.corr_sparsity.clq_mom_mtx_bases)
maximum(basis_sizes) < 2_000_000 ||
    error("structure reduction failed: pre-solve basis block reached $(maximum(basis_sizes))")
basis_hist = Dict(string(s) => count(==(s), basis_sizes) for s in unique(basis_sizes))
println("PROGRESS phase=assembled size=$(L) order=$(ORDER) cliques=$(length(sparsity.corr_sparsity.cliques)) " *
        "max_basis=$(maximum(basis_sizes)) basis_hist=$(basis_hist) assembly_s=$(round(assembly_s, digits=2))")
flush(stdout)

# ---- solve ----
solve_started = time()
result = cs_nctssos(problem, config; dualize = true)
obj_history = [Float64(real(result.objective))]
println("PROGRESS phase=solved size=$(L) order=$(ORDER) e_phs_per_site=$(obj_history[end]/L) " *
        "e0_lb_per_site=$(obj_history[end]/L + U/4)")
flush(stdout)
for r in 1:REFINE
    global result = cs_nctssos_higher(problem, result, config; dualize = true)
    push!(obj_history, Float64(real(result.objective)))
    println("PROGRESS phase=refined refinement=$(r)/$(REFINE) e0_lb_per_site=$(obj_history[end]/L + U/4)")
    flush(stdout)
end
solve_wall_s = time() - solve_started

termination = string(JuMP.termination_status(result.model))
primal      = string(JuMP.primal_status(result.model))
dual        = string(JuMP.dual_status(result.model))
raw_status  = string(JuMP.raw_status(result.model))
relgap = try JuMP.relative_gap(result.model) catch; nothing end
solver_time_s = try JuMP.solve_time(result.model) catch; nothing end

bound_total = Float64(real(result.objective))     # lower bound on min H_phs (total)
e_phs_per_site = bound_total / L
e0_lb_per_site = e_phs_per_site + U / 4            # -> oracle convention

rel_err = isnan(ORACLE) ? nothing : (ORACLE - e0_lb_per_site) / abs(ORACLE)
rel_err_ed = isnan(ORACLE_ED) ? nothing : (ORACLE_ED - e0_lb_per_site) / abs(ORACLE_ED)
valid_vs_ed = isnan(ORACLE_ED) ? nothing : (e0_lb_per_site <= ORACLE_ED + 1e-6)

moment_blocks = reduce(vcat, result.moment_matrix_sizes; init = Int[])
block_hist = Dict(string(s) => count(==(s), moment_blocks) for s in unique(moment_blocks))

println("PROGRESS phase=result size=$(L) status=$(termination) e0_lb_per_site=$(e0_lb_per_site) " *
        "oracle_thermo=$(ORACLE) rel_err=$(rel_err) valid_vs_ed=$(valid_vs_ed) " *
        "max_block=$(isempty(moment_blocks) ? 0 : maximum(moment_blocks)) solve_wall_s=$(round(solve_wall_s,digits=2))")
flush(stdout)

payload = Dict(
    "cell" => "hubbard-1d-lieb-wu--polyopt",
    "model" => "1D Hubbard chain (Lieb–Wu), half filling, PBC",
    "observable" => "e0 = E/L ground-state energy per site (certified lower bound)",
    "formulation" => "particle-hole-symmetric H_phs; e0 = objective/L + U/4",
    "size" => L,
    "fermionic_modes" => 2L,
    "U" => U, "t" => T, "order" => ORDER, "refinements" => REFINE,
    "cs_algo" => CS, "ts_algo" => TS, "boundary" => "PBC", "algebra" => "Fermionic (CAR)",
    "solver" => "Clarabel",
    "termination_status" => termination, "primal_status" => primal, "dual_status" => dual,
    "raw_status" => raw_status, "relative_gap" => relgap,
    "objective_phs_total" => bound_total,
    "e_phs_per_site" => e_phs_per_site,
    "e0_lb_per_site" => e0_lb_per_site,
    "oracle_e0_thermo" => isnan(ORACLE) ? nothing : ORACLE,
    "oracle_ed_per_site" => isnan(ORACLE_ED) ? nothing : ORACLE_ED,
    "rel_err_vs_thermo" => rel_err,
    "rel_err_vs_ed" => rel_err_ed,
    "valid_bound_vs_ed" => valid_vs_ed,
    "objective_history" => obj_history,
    "moment_matrix_block_count" => length(moment_blocks),
    "moment_matrix_max_block" => isempty(moment_blocks) ? 0 : maximum(moment_blocks),
    "moment_matrix_block_histogram" => block_hist,
    "n_unique_moment_matrix_elements" => result.n_unique_moment_matrix_elements,
    "clique_count" => length(sparsity.corr_sparsity.cliques),
    "moment_basis_size_histogram" => basis_hist,
    "ham_build_s" => ham_build_s, "polyopt_s" => polyopt_s,
    "assembly_s" => assembly_s, "solve_wall_s" => solve_wall_s, "solver_time_s" => solver_time_s,
    "julia_version" => string(VERSION),
    "nctssos_version" => string(Base.pkgversion(NCTSSoS)),
    "clarabel_version" => string(Base.pkgversion(Clarabel)),
    "slurm_job" => get(ENV, "SLURM_JOB_ID", nothing),
    "partition" => get(ENV, "SLURM_JOB_PARTITION", nothing),
    "cpus" => get(ENV, "SLURM_CPUS_PER_TASK", nothing),
    "node" => get(ENV, "SLURMD_NODENAME", nothing),
    "started" => Dates.format(started, dateformat"yyyy-mm-ddTHH:MM:SS.sssZ"),
    "ended" => Dates.format(now(UTC), dateformat"yyyy-mm-ddTHH:MM:SS.sssZ"),
)
open(OUTPUT, "w") do io
    JSON.print(io, payload, 2); println(io)
end
println("PROGRESS phase=manifest path=$(OUTPUT) status=$(termination)")
flush(stdout)
