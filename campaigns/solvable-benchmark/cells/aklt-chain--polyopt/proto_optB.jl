# Prototype: AKLT spin-1 chain via polyopt (NCTSSoS), Option B encoding.
# Spin-1 site i := two qubits {2i-1, 2i}; S^a_i = (1/2)(sigma^a_{2i-1}+sigma^a_{2i}).
# Triplet constraint sigma_{2i-1}.sigma_{2i} = 1 forces each qubit pair into the
# spin-1 (symmetric) subspace, so the constrained problem IS the AKLT chain.
# H = sum_bond [ S_i.S_j + (1/3)(S_i.S_j)^2 ], PBC.  Oracle: e0/site = -2/3 exactly.
using NCTSSoS, Clarabel, Printf

const MOI = NCTSSoS.MOI
const SILENT = MOI.OptimizerWithAttributes(Clarabel.Optimizer, MOI.Silent() => true)

function aklt_optB(L::Int; order::Int=2, pbc::Bool=true,
                   cs=NoElimination(), ts=NoElimination())
    nq = 2L
    registry, (σx, σy, σz) = create_pauli_variables(1:nq)
    S = [σx, σy, σz]
    Sop(a, i) = ComplexF64(1/2) * (S[a][2i-1] + S[a][2i])          # spin-1 component
    dot(i, j) = sum(Sop(a, i) * Sop(a, j) for a in 1:3)            # S_i . S_j
    bonds = pbc ? [(i, mod1(i+1, L)) for i in 1:L] : [(i, i+1) for i in 1:L-1]
    ham = sum(dot(i, j) + ComplexF64(1/3) * dot(i, j) * dot(i, j) for (i, j) in bonds)
    triplet(i) = sum(ComplexF64(1) * S[a][2i-1] * S[a][2i] for a in 1:3) - one(ham)
    eqs = [triplet(i) for i in 1:L]
    pop = polyopt(ham, registry; eq_constraints=eqs)
    config = SolverConfig(optimizer=SILENT, order=order, cs_algo=cs, ts_algo=ts)
    t0 = time()
    res = cs_nctssos(pop, config)
    dt = time() - t0
    return res, dt
end

for (L, order) in [(4, 2), (4, 3), (6, 2)]
    @printf("\n=== L=%d order=%d DENSE ===\n", L, order)
    res, dt = aklt_optB(L; order=order)
    elb = real(res.objective)
    @printf("E_lb = %.10f   e_lb/site = %.10f   (oracle -0.6666666667)  wall=%.1fs\n",
            elb, elb / L, dt)
    @printf("max moment block = %d   n_moment_elts = %d\n",
            maximum(maximum.(res.moment_matrix_sizes)), res.n_unique_moment_matrix_elements)
end
