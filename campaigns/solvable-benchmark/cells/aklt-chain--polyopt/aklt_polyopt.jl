# aklt_polyopt.jl — certified lower bound on the ground-state energy per site of
# the spin-1 AKLT chain via the moment-SOHS (NPA) hierarchy.
# Method: /method-polyopt -> /using-nctssos (free-NC spin-1 algebra, Clarabel SDP).
#
# Model:  H = Σ_bond [ S_i·S_j + (1/3)(S_i·S_j)^2 ],  spin-1, PBC.  Oracle e0/site = -2/3.
#
# Encoding (spin-1 has no native NCTSSoS constructor):
#   one free-NC label group per site {S^x_i,S^y_i,S^z_i} — different sites (groups)
#   auto-commute, onsite operators do not.  Onsite relations imposed as self-adjoint
#   equality constraints:  Casimir  Σ_a (S^a_i)^2 = 2   and  cubic  (S^a_i)^3 = S^a_i
#   (eigenvalues -1,0,1).  The su(2) commutators [S^a,S^b]=iε S^c are skew-Hermitian
#   and rejected by NCTSSoS's self-adjoint-moment-form invariant, so they are NOT
#   imposed; an optional real self-adjoint BOND-CUBIC constraint
#   (S_i·S_j)^3+2(S_i·S_j)^2-(S_i·S_j)-2 = 0 quantizes x=S_i·S_j to {-2,-1,+1}.
#
# What the bound is: WITHOUT bond-cubic, the order-2/3/4 relaxation certifies
# e/bond ≥ -3/4 = the vertex of the bond-energy parabola x+x^2/3 at x=-3/2 — the
# relaxation cannot see that S_i·S_j is quantized, so it slides x to the parabola
# minimum.  This is L-independent and scales to huge L (frustration-free ⇒ the
# per-bond decoupled bound is the global bound).  -2/3 is recovered only at L=3
# (the triangle finite-size artifact where all sites mutually couple).
using Clarabel, Dates, JSON, LinearAlgebra, NCTSSoS
const MOI = NCTSSoS.MOI

const L         = parse(Int,  ENV["AKLT_L"])
const ORDER     = parse(Int,  get(ENV, "AKLT_ORDER", "2"))
const CS        = get(ENV, "AKLT_CS", "MMD")             # MMD | MF | none
const TS        = get(ENV, "AKLT_TS", "MMD")             # MMD | MF | none
const PBC       = get(ENV, "AKLT_PBC", "1") == "1"
const BONDCUBIC = get(ENV, "AKLT_BONDCUBIC", "0") == "1"
const OUTPUT    = ENV["AKLT_OUTPUT_JSON"]
const ORACLE    = -2.0/3.0                                # exact e0 per site (and per bond)

elim(n) = n=="MF" ? MF() : n=="MMD" ? MMD() : n=="none" ? NoElimination() : error("bad elim $n")

started = now(UTC)
println("PROGRESS phase=build size=$L order=$ORDER cs=$CS ts=$TS pbc=$PBC bondcubic=$BONDCUBIC"); flush(stdout)

t_build = time()
registry, ops = create_noncommutative_variables([("S$i", 1:3) for i in 1:L])
Sa(a, i) = ops[i][a]
dot(i, j) = sum(Sa(a, i) * Sa(a, j) for a in 1:3)
bonds = PBC ? [(i, mod1(i+1, L)) for i in 1:L] : [(i, i+1) for i in 1:L-1]
nbonds = length(bonds)

# Hamiltonian as a single flat terms-vector (O(#terms) build, not an O(L^2) fold).
bondpoly(i, j) = (d = dot(i, j); d + (1/3) * d * d)
terms_vec = [(c, m) for (i, j) in bonds for (c, m) in terms(bondpoly(i, j))]
hamiltonian = Polynomial(terms_vec)
ham_build_s = time() - t_build
println("PROGRESS phase=ham-built size=$L bonds=$nbonds terms=$(length(terms_vec)) ham_build_s=$(round(ham_build_s,digits=2))"); flush(stdout)

# Self-adjoint onsite spin-1 relations (+ optional bond quantization).
eqs = Any[]
for i in 1:L
    push!(eqs, sum(Sa(a, i)^2 for a in 1:3) - 2 * one(hamiltonian))     # Casimir S^2 = 2
    for a in 1:3
        push!(eqs, Sa(a, i)^3 - Sa(a, i))                              # cubic (S^a)^3 = S^a
    end
end
if BONDCUBIC
    for (i, j) in bonds
        x = dot(i, j)
        push!(eqs, x*x*x + 2*x*x - x - 2*one(hamiltonian))             # x in {-2,-1,+1}
    end
end

problem = polyopt(hamiltonian, registry; eq_constraints = eqs)

solver = MOI.OptimizerWithAttributes(Clarabel.Optimizer,
    MOI.Silent() => true, MOI.RawOptimizerAttribute("max_iter") => 3000,
    MOI.RawOptimizerAttribute("tol_gap_abs") => 1e-8,
    MOI.RawOptimizerAttribute("tol_gap_rel") => 1e-8,
    MOI.RawOptimizerAttribute("tol_feas")    => 1e-8)
config = SolverConfig(optimizer = solver, order = ORDER, cs_algo = elim(CS), ts_algo = elim(TS))

# Probe protocol: assemble the SDP once, read block statistics, sanity-check.
t_asm = time()
sparsity = compute_sparsity(problem, config)
assembly_s = time() - t_asm
basis_sizes = length.(sparsity.corr_sparsity.clq_mom_mtx_bases)
maximum(basis_sizes) < 2_000_000 || error("structure reduction failed: block $(maximum(basis_sizes))")
clique_sizes = length.(sparsity.corr_sparsity.cliques)
basis_hist  = Dict(string(s) => count(==(s), basis_sizes)  for s in unique(basis_sizes))
clique_hist = Dict(string(s) => count(==(s), clique_sizes) for s in unique(clique_sizes))
println("PROGRESS phase=assembled size=$L cliques=$(length(clique_sizes)) max_basis=$(maximum(basis_sizes)) assembly_s=$(round(assembly_s,digits=2))"); flush(stdout)

# Kernel fusion: reuse the computed sparsity in moment_relax (cs_nctssos would
# recompute it, doubling the dominant assembly phase — the toric/tfim lesson).
t_relax = time()
moment_problem = NCTSSoS.moment_relax(problem, sparsity.corr_sparsity, sparsity.cliques_term_sparsities)
relax_build_s = time() - t_relax
println("PROGRESS phase=relaxed size=$L relax_build_s=$(round(relax_build_s,digits=2))"); flush(stdout)

t_solve = time()
raw = NCTSSoS.solve_sdp(moment_problem, solver; dualize = true)
solve_wall_s = time() - t_solve
bound_total = Float64(real(raw.objective))
e0_lb_per_site = bound_total / L
e0_lb_per_bond = bound_total / nbonds
rel_err = abs(e0_lb_per_site - ORACLE) / abs(ORACLE)
valid_bound = e0_lb_per_site <= ORACLE + 1e-6
termination = string(MOI.get(raw.model, MOI.TerminationStatus()))
println("PROGRESS phase=solved size=$L status=$termination e0_lb_per_site=$e0_lb_per_site e0_lb_per_bond=$e0_lb_per_bond rel_err=$rel_err valid=$valid_bound solve_wall_s=$(round(solve_wall_s,digits=2))"); flush(stdout)

payload = Dict(
    "cell" => "aklt-chain--polyopt",
    "model" => "spin-1 AKLT chain, H = Σ [S_i·S_j + (1/3)(S_i·S_j)^2], PBC=$(PBC)",
    "observable" => "e0 = E/L ground-state energy per site (certified LOWER bound)",
    "encoding" => "free-NC spin-1, one label group per site; onsite Casimir S^2=2 + cubic (S^a)^3=S^a" * (BONDCUBIC ? " + bond-cubic quantization x in {-2,-1,1}" : "; no su(2) commutators"),
    "size" => L, "n_bonds" => nbonds, "order" => ORDER, "cs_algo" => CS, "ts_algo" => TS,
    "bondcubic" => BONDCUBIC, "algebra" => "free NonCommutative (spin-1)", "solver" => "Clarabel",
    "termination_status" => termination,
    "objective_total" => bound_total,
    "e0_lb_per_site" => e0_lb_per_site, "e0_lb_per_bond" => e0_lb_per_bond,
    "oracle_e0_per_site" => ORACLE, "rel_err" => rel_err, "valid_bound" => valid_bound,
    "clique_count" => length(clique_sizes), "moment_matrix_max_block" => maximum(basis_sizes),
    "moment_basis_size_histogram" => basis_hist, "clique_size_histogram" => clique_hist,
    "n_unique_moment_matrix_elements" => raw.n_unique_elements,
    "ham_build_s" => ham_build_s, "assembly_s" => assembly_s,
    "relax_build_s" => relax_build_s, "solve_wall_s" => solve_wall_s,
    "julia_version" => string(VERSION), "nctssos_version" => string(Base.pkgversion(NCTSSoS)),
    "clarabel_version" => string(Base.pkgversion(Clarabel)),
    "blas_threads" => BLAS.get_num_threads(),
    "slurm_job" => get(ENV, "SLURM_JOB_ID", nothing),
    "partition" => get(ENV, "SLURM_JOB_PARTITION", nothing),
    "cpus" => get(ENV, "SLURM_CPUS_PER_TASK", nothing), "node" => get(ENV, "SLURMD_NODENAME", nothing),
    "started" => Dates.format(started, dateformat"yyyy-mm-ddTHH:MM:SS.sssZ"),
    "ended"   => Dates.format(now(UTC), dateformat"yyyy-mm-ddTHH:MM:SS.sssZ"))
open(OUTPUT, "w") do io
    JSON.print(io, payload, 2); println(io)
end
println("PROGRESS phase=manifest path=$OUTPUT status=$termination e0_lb_per_site=$e0_lb_per_site"); flush(stdout)
