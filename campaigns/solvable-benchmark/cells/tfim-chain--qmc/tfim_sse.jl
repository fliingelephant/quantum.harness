using Carlo
using Carlo.JobTools
using LinearAlgebra
using StochasticSeriesExpansion

struct TFIMChain <: StochasticSeriesExpansion.AbstractModel
    L::Int
    J::Float64
    h::Float64
end

TFIMChain(params::AbstractDict{Symbol,<:Any}) =
    TFIMChain(params[:L], params[:J], params[:h])

StochasticSeriesExpansion.leg_count(::Type{<:TFIMChain}) = 4
StochasticSeriesExpansion.normalization_site_count(model::TFIMChain) = model.L
StochasticSeriesExpansion.get_opstring_estimators(::TFIMChain) = DataType[]

function StochasticSeriesExpansion.generate_sse_data(model::TFIMChain)
    identity2 = Matrix{Float64}(I, 2, 2)
    sigma_z_in_x_basis = [0.0 1.0; 1.0 0.0]
    sigma_x_in_x_basis = [1.0 0.0; 0.0 -1.0]
    bond_hamiltonian =
        -model.J * kron(sigma_z_in_x_basis, sigma_z_in_x_basis) -
        (model.h / 2) *
        (kron(sigma_x_in_x_basis, identity2) + kron(identity2, sigma_x_in_x_basis))
    vertex_data = [StochasticSeriesExpansion.VertexData(
        (2, 2),
        bond_hamiltonian;
        energy_offset_factor = 0.25,
    )]
    bonds = [
        StochasticSeriesExpansion.SSEBond(1, (site, mod1(site + 1, model.L))) for
        site in 1:model.L
    ]
    return StochasticSeriesExpansion.SSEData(vertex_data, bonds)
end

L = parse(Int, ENV["TFIM_L"])
J = parse(Float64, get(ENV, "TFIM_J", "1.0"))
h = parse(Float64, get(ENV, "TFIM_H", "1.0"))
beta_factors = parse.(Float64, split(ENV["TFIM_BETA_FACTORS"], ','))

tm = TaskMaker()
tm.sweeps = parse(Int, ENV["TFIM_SWEEPS"])
tm.thermalization = parse(Int, ENV["TFIM_THERMALIZATION"])
tm.binsize = parse(Int, ENV["TFIM_BINSIZE"])
tm.model = TFIMChain
tm.L = L
tm.J = J
tm.h = h

for beta_factor in beta_factors
    beta = beta_factor * L
    tm.beta = beta
    tm.beta_factor = beta_factor
    tm.T = inv(beta)
    tm.init_opstring_cutoff = ceil(Int, 8 * L * beta * (J + h))
    task(tm)
end

job = JobInfo(
    ENV["TFIM_OUTPUT_PREFIX"],
    StochasticSeriesExpansion.MC;
    run_time = ENV["TFIM_CARLO_RUNTIME"],
    checkpoint_time = "10:00",
    tasks = make_tasks(tm),
)

println("PROGRESS job-ready L=$(L) sweeps=$(tm.sweeps) beta_factors=$(beta_factors)")
flush(stdout)
start(job, ARGS)
