using Carlo.ResultTools
using DataFrames
using Dates
using JSON
using Measurements

number(x) = Float64(Measurements.value(x))
errorbar(x) = Float64(Measurements.uncertainty(x))

frame = DataFrame(ResultTools.dataframe(ENV["ISING_RESULTS_JSON"]))
observations = Dict{String,Any}[]
for row in eachrow(frame)
    push!(observations, Dict(
        "L" => Int(row.Lx),
        "T" => Float64(row.T),
        "energy_per_site" => number(row.Energy),
        "energy_sigma" => errorbar(row.Energy),
        "average_sign" => number(row.Sign),
        "sign_sigma" => errorbar(row.Sign),
        "acceptance" => number(row.Acceptance),
        "acceptance_sigma" => errorbar(row.Acceptance),
        "abs_magnetization" => number(row.AbsMagnetization),
        "abs_magnetization_sigma" => errorbar(row.AbsMagnetization),
    ))
    println(
        "PROGRESS estimate L=$(Int(row.Lx)) E=$(number(row.Energy)) " *
        "sigma=$(errorbar(row.Energy)) sign=$(number(row.Sign)) " *
        "acceptance=$(number(row.Acceptance))",
    )
    flush(stdout)
end

manifest = Dict(
    "status" => "ok",
    "cell" => "ising-2d-onsager--qmc",
    "job_id" => parse(Int, ENV["SLURM_JOB_ID"]),
    "partition" => ENV["SLURM_JOB_PARTITION"],
    "cpus" => parse(Int, ENV["SLURM_CPUS_PER_TASK"]),
    "node" => ENV["SLURMD_NODENAME"],
    "started" => ENV["ISING_STARTED"],
    "updated" => Dates.format(now(UTC), dateformat"yyyy-mm-ddTHH:MM:SS.sssZ"),
    "sweeps_target" => parse(Int, ENV["ISING_SWEEPS"]),
    "thermalization" => parse(Int, ENV["ISING_THERMALIZATION"]),
    "binsize" => parse(Int, ENV["ISING_BINSIZE"]),
    "mpi_ranks" => parse(Int, ENV["SLURM_CPUS_PER_TASK"]),
    "chains" => parse(Int, ENV["ISING_CHAINS_ACTUAL"]),
    "observations" => observations,
)

open(ENV["ISING_MANIFEST_JSON"], "w") do io
    JSON.print(io, manifest, 2)
    println(io)
end
