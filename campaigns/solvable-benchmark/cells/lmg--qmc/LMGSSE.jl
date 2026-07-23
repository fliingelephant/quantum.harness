module LMGSSE

# Custom StochasticSeriesExpansion.jl model for the Lipkin-Meshkov-Glick model
#
#   H = -(J/N) S_x^2 - h S_z ,   S_a = (1/2) sum_i sigma^a_i  (collective spin)
#
# Expanded into pairwise spin-1/2 operators (s^a = sigma^a/2):
#   -(J/N) S_x^2 = -(2J/N) sum_{i<j} s_i^x s_j^x  -  J/4          (self-term J/4 const)
#   -h S_z       = -h sum_i s_i^z
# => H = -(2J/N) sum_{i<j} s_i^x s_j^x - h sum_i s_i^z .   (H_oracle, no constant)
#
# SSE sign-freeness AND worm-compatibility (fully-connected / Curie-Weiss
# transverse-field Ising ferromagnet). CRUCIAL BASIS CHOICE: work in the physical
# z-basis. Then
#   - the field -h S_z is DIAGONAL (no worm needed; folded onto the bonds exactly
#     as MagnetModel distributes hz/coordination), and
#   - the all-to-all coupling -(2J/N) s_i^x s_j^x is the OFF-DIAGONAL 2-site term.
# This matters because the abstract-loop worm flips its entry+exit legs together,
# so it samples 2-site *correlated* flips (like Heisenberg S+S-) but CANNOT create
# single-site flips. The x-basis form (Ising diagonal, field = single-site flip)
# is sign-free too, but the field is then unreachable by the worm and comes out
# inert -- verified empirically. The z-basis form keeps every off-diagonal on a
# 2-site bond, which the worm handles.
#
# Sign: in construct_vertices the weight sign is sign(-H_bond[i,j]); the coupling
# -(2J/N) s^x s^x (J>0, ferromagnetic) gives -H off-diagonal = +J/(2N) >= 0 on
# every vertex -> sign == +1 always (sign-free). The field is diagonal (no sign).
#
# Bond Hamiltonian on pair (i,j), computational z-basis:
#   H_bond = -(2J/N) s_i^x s_j^x  -  (h/(N-1)) (s_i^z + s_j^z)
# Summing all N-1 bonds per site reconstructs the field, so
#   sum_{i<j} H_bond = -(J/N) S_x^2 + J/4 - h S_z = H_oracle + J/4 .
# Hence  e0_oracle_per_spin = E_sse_per_spin - J/(4N)  (exact, applied downstream).

using Carlo
using StochasticSeriesExpansion
using LinearAlgebra

import StochasticSeriesExpansion:
    AbstractModel,
    generate_sse_data,
    leg_count,
    normalization_site_count,
    get_opstring_estimators,
    VertexData,
    SSEBond,
    SSEData,
    SSESite

struct LMGModel <: AbstractModel
    N::Int
    J::Float64
    h::Float64
end

function LMGModel(params::AbstractDict)
    N = Int(params[:N])
    J = Float64(get(params, :J, 1.0))
    h = Float64(get(params, :h, 0.5))
    return LMGModel(N, J, h)
end

# 2-site bond operators => 4 legs; algorithmic sites == physical sites == N.
leg_count(::Type{LMGModel}) = 4
normalization_site_count(m::LMGModel) = m.N
# Energy comes for free from the operator count (:Energy evaluable in sse.jl);
# no operator-string estimator needed.
get_opstring_estimators(m::LMGModel) = Type[]

function bond_hamiltonian(N::Integer, J::Real, h::Real)
    sx = [0.0 0.5; 0.5 0.0]      # off-diagonal 2-site coupling axis (physical s^x)
    sz = [0.5 0.0; 0.0 -0.5]     # diagonal field axis (physical s^z)
    id = Matrix{Float64}(I, 2, 2)
    return -(2J / N) * kron(sx, sx) - (h / (N - 1)) * (kron(sz, id) + kron(id, sz))
end

function generate_sse_data(m::LMGModel)
    Hb = bond_hamiltonian(m.N, m.J, m.h)
    vertex_data = [VertexData((2, 2), Hb)]     # one bond type (all bonds identical)

    N = m.N
    nb = N * (N - 1) ÷ 2
    bonds = Vector{SSEBond{2}}(undef, nb)
    # Threaded triangular fill (rows independent): row i starts at
    # base_i = (i-1)N - i(i-1)/2 and holds (i,j) for j = i+1..N. At hero sizes
    # the bond list is O(N^2) ~ 10^2..10^3 GB and the fill is memory-bandwidth
    # bound; run with julia -t <threads> to cut minutes of setup wall.
    Threads.@threads for i in 1:N-1
        base = (i - 1) * N - (i * (i - 1)) ÷ 2
        @inbounds for j in i+1:N
            bonds[base+j-i] = SSEBond(1, (i, j))
        end
    end
    # Direct SSEData construction: all bonds identical, so the site list is N
    # dim-2 sites and the total energy_offset is nb * (per-bond offset). This
    # skips the two O(N^2) passes (maximum over sites, sum over bonds) that the
    # convenience SSEData(vertex_data, bonds) would do -- matters at large N.
    sites = [SSESite(2) for _ in 1:N]
    energy_offset = nb * vertex_data[1].energy_offset
    return SSEData(vertex_data, sites, bonds, energy_offset)
end

end # module
