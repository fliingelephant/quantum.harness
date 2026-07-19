using Carlo.ResultTools
using DataFrames
using Dates
using JSON
using Measurements

result_file = ENV["TFIM_RESULTS_JSON"]
manifest_file = ENV["TFIM_MANIFEST_JSON"]
frame = DataFrame(ResultTools.dataframe(result_file))

number(x) = Float64(Measurements.value(x))
errorbar(x) = Float64(Measurements.uncertainty(x))

observations = Dict{String,Any}[]
for row in eachrow(frame)
    observation = Dict{String,Any}(
        "L" => Int(row.L),
        "J" => Float64(row.J),
        "h" => Float64(row.h),
        "beta" => Float64(row.beta),
        "beta_factor" => Float64(row.beta_factor),
        "T" => Float64(row.T),
        "energy_per_site" => number(row.Energy),
        "energy_sigma" => errorbar(row.Energy),
        "average_sign" => number(row.Sign),
        "sign_sigma" => errorbar(row.Sign),
    )
    if hasproperty(row, :WormLengthFraction)
        observation["worm_length_fraction"] = number(row.WormLengthFraction)
        observation["worm_length_fraction_sigma"] = errorbar(row.WormLengthFraction)
    end
    push!(observations, observation)
    println(
        "PROGRESS estimate L=$(Int(row.L)) beta=$(Float64(row.beta)) " *
        "E=$(number(row.Energy)) sigma=$(errorbar(row.Energy)) " *
        "sign=$(number(row.Sign))",
    )
    flush(stdout)
end

manifest = Dict(
    "status" => "ok",
    "cell" => "tfim-chain--qmc",
    "job_id" => parse(Int, ENV["SLURM_JOB_ID"]),
    "partition" => ENV["SLURM_JOB_PARTITION"],
    "cpus" => parse(Int, ENV["SLURM_CPUS_PER_TASK"]),
    "node" => ENV["SLURMD_NODENAME"],
    "started" => ENV["TFIM_STARTED"],
    "updated" => Dates.format(now(UTC), dateformat"yyyy-mm-ddTHH:MM:SS.sssZ"),
    "sweeps_target" => parse(Int, ENV["TFIM_SWEEPS"]),
    "thermalization" => parse(Int, ENV["TFIM_THERMALIZATION"]),
    "binsize" => parse(Int, ENV["TFIM_BINSIZE"]),
    "beta_factors" => parse.(Float64, split(ENV["TFIM_BETA_FACTORS"], ',')),
    "observations" => observations,
)

open(manifest_file, "w") do io
    JSON.print(io, manifest, 2)
    println(io)
end
