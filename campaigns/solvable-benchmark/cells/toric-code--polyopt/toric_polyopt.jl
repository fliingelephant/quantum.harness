# toric_polyopt.jl — certified lower bound on the ground-state energy per qubit of
# the 2D toric code on an L×L square-lattice torus, via the moment-SOHS (NPA)
# hierarchy.  Method: /method-polyopt -> /using-nctssos (Pauli algebra, Clarabel SDP).
#
# Model:  H = -Σ_v A_v - Σ_p B_p,  A_v = ∏_{e∈star(v)} σx_e ,  B_p = ∏_{e∈plaq(p)} σz_e
#   qubits on the 2L² edges of the torus; each star / plaquette is a 4-body Pauli word.
#   All A_v, B_p commute (share 0 or 2 edges) → commuting-projector stabilizer model.
#
# Observable: e0 = E/(2L²), ground-state energy per qubit, certified LOWER bound.
#   Analytic oracle e0 = -1: the ground state is the simultaneous +1 eigenstate of
#   every stabilizer (frustration-free), so E0 = -(#stars+#plaq) = -2L², e0 = -1.
#
# Why low order is EXACT here (unlike frustrated models): every stabilizer W is a
# Hermitian Pauli word with W²=I, so its operator norm is 1 and 1-W = ½(1-W)² is a
# single Hermitian square.  H - E0 = Σ(1-A_v) + Σ(1-B_p) is thus a sum of Hermitian
# squares realizable at order 2, where each 4-body word W = (σ_{e1}σ_{e2})(σ_{e3}σ_{e4})
# appears as an off-diagonal moment M[σ_{e1}σ_{e2}, σ_{e3}σ_{e4}] = ℓ(W), whose PSD
# 2×2 minor forces ℓ(W) ≤ 1.  Frustration-free ⇒ all bounds saturate simultaneously,
# so the loosest decoupled bound already equals E0.  rel_err → solver residual.

using Clarabel
using Dates
using JSON
using JuMP
using LinearAlgebra
using NCTSSoS

const L        = parse(Int, ENV["TORIC_L"])
const ORDER    = parse(Int, get(ENV, "TORIC_ORDER", "2"))
const CS       = get(ENV, "TORIC_CS", "MF")       # MF | MMD | none
const TS       = get(ENV, "TORIC_TS", "MMD")      # MMD | MF | none
const OUTPUT   = ENV["TORIC_OUTPUT_JSON"]

const N        = 2 * L * L                        # number of qubits (edges)
const ORACLE   = -1.0                             # analytic e0 per qubit (frustration-free)

elim(name) = name == "MF"  ? MF()  :
             name == "MMD" ? MMD() :
             name == "none" ? NoElimination() : error("unknown elimination $name")

# --- edge / star / plaquette geometry, mirroring .knowledge/solvable/toric-code/oracle.py
#     edge = (site (x,y), direction d): d=0 horizontal(+x), d=1 vertical(+y); 0-based → +1 for Julia
edge_index(x, y, d) = 2 * ((mod(y, L)) * L + mod(x, L)) + d + 1
star_edges(x, y)      = (edge_index(x, y, 0), edge_index(x - 1, y, 0),
                         edge_index(x, y, 1), edge_index(x, y - 1, 1))
plaquette_edges(x, y) = (edge_index(x, y, 0), edge_index(x, y + 1, 0),
                         edge_index(x, y, 1), edge_index(x + 1, y, 1))

started = now(UTC)
println("PROGRESS phase=build size=$(L) qubits=$(N) order=$(ORDER) cs=$(CS) ts=$(TS)")
flush(stdout)

build_started = time()
registry, (σx, σy, σz) = create_pauli_variables(1:N)

# Build the Hamiltonian as a flat terms-vector (single Polynomial construction), so
# the polynomial addition is O(#terms) once rather than an O(#terms²) serial fold.
# Comprehensions (own scope) — no top-level mutable counter (Julia file-scope rules).
stab_term(σ, e) = only(terms(σ[e[1]] * σ[e[2]] * σ[e[3]] * σ[e[4]]))
star_terms = [stab_term(σx, star_edges(x, y))      for y in 0:L-1 for x in 0:L-1]
plaq_terms = [stab_term(σz, plaquette_edges(x, y)) for y in 0:L-1 for x in 0:L-1]
terms_vec  = [(ComplexF64(-1.0) * c, m) for (c, m) in vcat(star_terms, plaq_terms)]
hamiltonian = Polynomial(terms_vec)
ham_build_s = time() - build_started
println("PROGRESS phase=ham-built size=$(L) terms=$(length(terms_vec)) ham_build_s=$(round(ham_build_s, digits=2))")
flush(stdout)

problem = polyopt(hamiltonian, registry)

solver = optimizer_with_attributes(
    Clarabel.Optimizer,
    "verbose"     => true,
    "max_iter"    => 2000,
    "tol_gap_abs" => 1.0e-8,
    "tol_gap_rel" => 1.0e-8,
    "tol_feas"    => 1.0e-8,
)
config = SolverConfig(optimizer = solver, order = ORDER, cs_algo = elim(CS), ts_algo = elim(TS))

# --- assemble / size the SDP before solving (probe protocol) ---
assembly_started = time()
sparsity = compute_sparsity(problem, config)
assembly_s = time() - assembly_started
basis_sizes = length.(sparsity.corr_sparsity.clq_mom_mtx_bases)
maximum(basis_sizes) < 2_000_000 ||
    error("structure reduction failed: pre-solve basis block reached $(maximum(basis_sizes))")
basis_hist = Dict(string(s) => count(==(s), basis_sizes) for s in unique(basis_sizes))
clique_sizes = length.(sparsity.corr_sparsity.cliques)
clique_hist = Dict(string(s) => count(==(s), clique_sizes) for s in unique(clique_sizes))
println("PROGRESS phase=assembled size=$(L) cliques=$(length(sparsity.corr_sparsity.cliques)) " *
        "max_basis=$(maximum(basis_sizes)) basis_hist=$(basis_hist) assembly_s=$(round(assembly_s, digits=2))")
flush(stdout)

# --- build the SDP from the ALREADY-computed sparsity (kernel fusion) ---
# cs_nctssos recomputes sparsity internally, doubling the dominant assembly phase
# (measured: L=112 assembly alone 5557 s — the un-fused run timed out re-doing it).
# Same fusion the tfim-chain cell used: moment_relax + solve_sdp on the probe output.
ts_blocks = [length(b) for tsv in sparsity.cliques_term_sparsities for ts in tsv for b in ts.block_bases]
block_hist = Dict(string(s) => count(==(s), ts_blocks) for s in unique(ts_blocks))
relax_started = time()
moment_problem = NCTSSoS.moment_relax(problem, sparsity.corr_sparsity, sparsity.cliques_term_sparsities)
relax_build_s = time() - relax_started
println("PROGRESS phase=relaxed size=$(L) max_ts_block=$(isempty(ts_blocks) ? 0 : maximum(ts_blocks)) relax_build_s=$(round(relax_build_s, digits=2))")
flush(stdout)

solve_started = time()
raw = NCTSSoS.solve_sdp(moment_problem, solver; dualize = true)
solve_wall_s = time() - solve_started
println("PROGRESS phase=solved size=$(L) e0_lb_per_qubit=$(Float64(real(raw.objective))/N)")
flush(stdout)

termination = string(JuMP.termination_status(raw.model))
primal      = string(JuMP.primal_status(raw.model))
dual        = string(JuMP.dual_status(raw.model))
raw_status  = string(JuMP.raw_status(raw.model))
relgap = try JuMP.relative_gap(raw.model) catch; nothing end
solver_time_s = try JuMP.solve_time(raw.model) catch; nothing end

bound_total   = Float64(real(raw.objective))        # lower bound on min H (total)
e0_lb_per_qubit = bound_total / N
rel_err = abs(e0_lb_per_qubit - ORACLE) / abs(ORACLE)
valid_bound = e0_lb_per_qubit <= ORACLE + 1e-6      # a true lower bound must sit ≤ E0/qubit

moment_blocks = ts_blocks

println("PROGRESS phase=result size=$(L) status=$(termination) e0_lb_per_qubit=$(e0_lb_per_qubit) " *
        "oracle=$(ORACLE) rel_err=$(rel_err) valid_bound=$(valid_bound) " *
        "max_block=$(isempty(moment_blocks) ? 0 : maximum(moment_blocks)) solve_wall_s=$(round(solve_wall_s,digits=2))")
flush(stdout)

payload = Dict(
    "cell" => "toric-code--polyopt",
    "model" => "2D toric code, L×L square torus, H = -Σ A_v - Σ B_p, PBC×PBC",
    "observable" => "e0 = E/(2L²) ground-state energy per qubit (certified lower bound)",
    "size" => L, "qubits" => N,
    "order" => ORDER, "cs_algo" => CS, "ts_algo" => TS,
    "kernel_fusion" => "reuse compute_sparsity output in moment_relax (no internal recompute)",
    "algebra" => "Pauli", "boundary" => "PBC×PBC (torus)", "solver" => "Clarabel",
    "termination_status" => termination, "primal_status" => primal, "dual_status" => dual,
    "raw_status" => raw_status, "relative_gap" => relgap,
    "objective_total" => bound_total,
    "e0_lb_per_qubit" => e0_lb_per_qubit,
    "oracle_e0_per_qubit" => ORACLE,
    "rel_err" => rel_err,
    "valid_bound" => valid_bound,
    "moment_matrix_block_count" => length(moment_blocks),
    "moment_matrix_max_block" => isempty(moment_blocks) ? 0 : maximum(moment_blocks),
    "moment_matrix_block_histogram" => block_hist,
    "n_unique_moment_matrix_elements" => raw.n_unique_elements,
    "clique_count" => length(sparsity.corr_sparsity.cliques),
    "clique_size_histogram" => clique_hist,
    "moment_basis_size_histogram" => basis_hist,
    "ham_build_s" => ham_build_s, "assembly_s" => assembly_s,
    "relax_build_s" => relax_build_s,
    "solve_wall_s" => solve_wall_s, "solver_time_s" => solver_time_s,
    "julia_version" => string(VERSION),
    "nctssos_version" => string(Base.pkgversion(NCTSSoS)),
    "clarabel_version" => string(Base.pkgversion(Clarabel)),
    "julia_threads" => Threads.nthreads(), "blas_threads" => BLAS.get_num_threads(),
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
