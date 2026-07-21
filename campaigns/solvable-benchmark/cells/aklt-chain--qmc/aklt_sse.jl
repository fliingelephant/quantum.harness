using Carlo
using Carlo.JobTools
using LinearAlgebra
using StochasticSeriesExpansion

# ---------------------------------------------------------------------------
# AKLT spin-1 chain for StochasticSeriesExpansion.jl (custom AbstractModel).
#
# Bond (ORACLE convention):  h = S_i.S_j + (1/3)(S_i.S_j)^2   (per bond),
# giving exact e0/site = -2/3 on the PBC chain.  This is a *thermal* observable
# (energy at large beta), so it IS expressible by SSE.
#
# Sign structure: the biquadratic double-spin-flip <+1,-1|h|-1,+1> = +1/3 is a
# POSITIVE off-diagonal element that no single-site basis can remove (verified
# in sign_probe.py). The engine (vertex_data.jl:163-164) runs it anyway, storing
# |weight| and a sign in {+1,-1}, and reports <Sign>, <SignEnergy>, Energy =
# SignEnergy/Sign. An optional sublattice z-rotation gauge (AKLT_GAUGE=1) flips
# the *bilinear* off-diagonals negative, cutting negative-sign vertices from 10
# to the 2 irreducible biquadratic ones -> milder (but nonzero) sign problem.
# ---------------------------------------------------------------------------

const s2 = sqrt(2.0)
const Sz = Float64[1 0 0; 0 0 0; 0 0 -1]
const Sp = Float64[0 s2 0; 0 0 s2; 0 0 0]          # basis order |+1>,|0>,|-1>
const Sm = Matrix(Sp')
const Sx = 0.5 * (Sp + Sm)
const SyIm = 0.5 * (Sp - Sm)                        # Sy = -i*SyIm  =>  Sy.Sy = -SyIm*SyIm
const I3 = Matrix{Float64}(I, 3, 3)
const Uz = Float64[-1 0 0; 0 1 0; 0 0 -1]           # e^{i pi Sz}: S+ -> -S+

function aklt_bond(; gauge_even_leg::Bool)
    SS = kron(Sx, Sx) - kron(SyIm, SyIm) + kron(Sz, Sz)   # S.S' (real)
    h = SS + (1.0 / 3.0) * (SS * SS)
    if gauge_even_leg
        G = kron(I3, Uz)                              # z-rotation on the 2nd (even) leg
        h = G * h * G                                 # Uz is real, symmetric, involutory
    end
    return h
end

struct AKLTChain <: StochasticSeriesExpansion.AbstractModel
    L::Int
    gauge::Bool
end
AKLTChain(p::AbstractDict{Symbol,<:Any}) = AKLTChain(p[:L], get(p, :gauge, true))

StochasticSeriesExpansion.leg_count(::Type{<:AKLTChain}) = 4
StochasticSeriesExpansion.normalization_site_count(m::AKLTChain) = m.L
StochasticSeriesExpansion.get_opstring_estimators(::AKLTChain) = DataType[]

function StochasticSeriesExpansion.generate_sse_data(model::AKLTChain)
    L = model.L
    if model.gauge
        # Consistent sublattice gauge: every bond listed as (odd A, even B) so the
        # z-rotation always sits on the even leg. Requires even L (bipartite PBC).
        @assert iseven(L) "gauge mode needs even L for a consistent bipartite chain"
        hAB = aklt_bond(gauge_even_leg = true)
        vertex_data = [StochasticSeriesExpansion.VertexData((3, 3), hAB)]
        # every bond ordered (odd A, even B) so the z-gauge sits on the even leg
        bonds = [
            StochasticSeriesExpansion.SSEBond(
                1,
                isodd(site) ? (site, mod1(site + 1, L)) : (mod1(site + 1, L), site),
            ) for site in 1:L
        ]
    else
        h = aklt_bond(gauge_even_leg = false)
        vertex_data = [StochasticSeriesExpansion.VertexData((3, 3), h)]
        bonds = [StochasticSeriesExpansion.SSEBond(1, (site, mod1(site + 1, L))) for site in 1:L]
    end
    return StochasticSeriesExpansion.SSEData(vertex_data, bonds)
end

# ---------------------------------------------------------------------------
# AKLT_LS = comma list of chain lengths (falls back to single AKLT_L)
Ls     = parse.(Int, split(get(ENV, "AKLT_LS", get(ENV, "AKLT_L", "8")), ','))
gauge  = parse(Int, get(ENV, "AKLT_GAUGE", "1")) == 1
betas  = parse.(Float64, split(ENV["AKLT_BETAS"], ','))

tm = TaskMaker()
tm.sweeps        = parse(Int, ENV["AKLT_SWEEPS"])
tm.thermalization = parse(Int, ENV["AKLT_THERM"])
tm.binsize       = parse(Int, ENV["AKLT_BINSIZE"])
tm.model = AKLTChain
tm.gauge = gauge

for L in Ls
    tm.L = L
    for beta in betas
        tm.T = inv(beta)
        tm.beta = beta
        tm.init_opstring_cutoff = ceil(Int, 6 * L * beta)
        task(tm)
    end
end

job = JobInfo(
    ENV["AKLT_OUTPUT_PREFIX"],
    StochasticSeriesExpansion.MC;
    run_time = get(ENV, "AKLT_RUNTIME", "24:00:00"),
    checkpoint_time = "10:00",
    tasks = make_tasks(tm),
)

println("PROGRESS job-ready Ls=$(Ls) gauge=$(gauge) betas=$(betas) sweeps=$(tm.sweeps)")
flush(stdout)
start(job, ARGS)
