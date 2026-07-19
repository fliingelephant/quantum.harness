using Carlo
using Carlo.JobTools
using HDF5
using Random

module Ising2D

using Carlo
using HDF5

mutable struct MC <: AbstractMC
    T::Float64
    spins::Matrix{Int8}
    sweep_count::Int
    progress_every::Int
    acceptance::Float64
end

function MC(params::AbstractDict)
    Lx = params[:Lx]
    Ly = get(params, :Ly, Lx)
    return MC(params[:T], zeros(Int8, Lx, Ly), 0, params[:progress_every], 0.0)
end

periodic_elem(spins::AbstractArray, x::Integer, y::Integer) =
    spins[mod1(x, size(spins, 1)), mod1(y, size(spins, 2))]

function Carlo.init!(mc::MC, ctx::MCContext, params::AbstractDict)
    mc.spins .= rand(ctx.rng, Bool, size(mc.spins)) .* 2 .- 1
    return nothing
end

function Carlo.sweep!(mc::MC, ctx::MCContext)
    accepted = 0
    for _ in eachindex(mc.spins)
        i = rand(ctx.rng, eachindex(mc.spins))
        x, y = fldmod1(i, size(mc.spins, 1))
        neighbor_sum =
            periodic_elem(mc.spins, x + 1, y) + periodic_elem(mc.spins, x - 1, y) +
            periodic_elem(mc.spins, x, y + 1) + periodic_elem(mc.spins, x, y - 1)
        ratio = exp(-2.0 * mc.spins[x, y] * neighbor_sum / mc.T)
        if ratio >= 1 || ratio > rand(ctx.rng)
            mc.spins[x, y] *= -1
            accepted += 1
        end
    end
    mc.sweep_count += 1
    mc.acceptance = accepted / length(mc.spins)
    if mc.sweep_count % mc.progress_every == 0
        energy = 0.0
        for y in axes(mc.spins, 2), x in axes(mc.spins, 1)
            energy -= mc.spins[x, y] * (
                periodic_elem(mc.spins, x + 1, y) + periodic_elem(mc.spins, x, y + 1)
            )
        end
        println(
            "PROGRESS sweep=$(mc.sweep_count) L=$(size(mc.spins, 1)) " *
            "energy=$(energy / length(mc.spins)) acceptance=$(mc.acceptance)",
        )
        flush(stdout)
    end
    return nothing
end

function Carlo.measure!(mc::MC, ctx::MCContext)
    energy = 0.0
    magnetization = sum(mc.spins) / length(mc.spins)
    for y in axes(mc.spins, 2), x in axes(mc.spins, 1)
        energy -= mc.spins[x, y] * (
            periodic_elem(mc.spins, x + 1, y) + periodic_elem(mc.spins, x, y + 1)
        )
    end
    energy_per_site = energy / length(mc.spins)
    measure!(ctx, :Energy, energy_per_site)
    measure!(ctx, :Energy2, energy_per_site^2)
    measure!(ctx, :Magnetization, magnetization)
    measure!(ctx, :AbsMagnetization, abs(magnetization))
    measure!(ctx, :Magnetization2, magnetization^2)
    measure!(ctx, :Magnetization4, magnetization^4)
    measure!(ctx, :Acceptance, mc.acceptance)
    measure!(ctx, :Sign, 1.0)
    return nothing
end

function Carlo.register_evaluables(::Type{MC}, eval::AbstractEvaluator, params::AbstractDict)
    T = params[:T]
    N = params[:Lx] * get(params, :Ly, params[:Lx])
    evaluate!(eval, :SpecificHeat, (:Energy2, :Energy)) do energy2, energy
        N * (energy2 - energy^2) / T^2
    end
    evaluate!(eval, :BinderRatio, (:Magnetization2, :Magnetization4)) do mag2, mag4
        mag2 * mag2 / mag4
    end
    return nothing
end

function Carlo.write_checkpoint(mc::MC, out::HDF5.Group)
    out["spins"] = mc.spins
    out["sweep_count"] = mc.sweep_count
    return nothing
end

function Carlo.read_checkpoint!(mc::MC, input::HDF5.Group)
    mc.spins .= read(input, "spins")
    mc.sweep_count = read(input, "sweep_count")
    return nothing
end

end

L = parse(Int, ENV["ISING_L"])
tm = TaskMaker()
tm.sweeps = parse(Int, ENV["ISING_SWEEPS"])
tm.thermalization = parse(Int, ENV["ISING_THERMALIZATION"])
tm.binsize = parse(Int, ENV["ISING_BINSIZE"])
tm.Lx = L
tm.Ly = L
tm.T = parse(Float64, ENV["ISING_T"])
tm.progress_every = parse(Int, ENV["ISING_PROGRESS_EVERY"])
task(tm)

job = JobInfo(
    ENV["ISING_OUTPUT_PREFIX"],
    Ising2D.MC;
    run_time = ENV["ISING_CARLO_RUNTIME"],
    checkpoint_time = "10:00",
    tasks = make_tasks(tm),
    rng = Random.Xoshiro,
)

println(
    "PROGRESS job-ready L=$(L) T=$(tm.T) sweeps=$(tm.sweeps) " *
    "thermalization=$(tm.thermalization) binsize=$(tm.binsize)",
)
flush(stdout)
start(job, ARGS)
