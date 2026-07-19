using Dates
using Printf
using Base.Threads

const J = 1.0
const H = 1.0
const ALPHA = 0.3
const ORDER_TOL = 1.0e-8
const ENERGY_TOL = 1.0e-10
const MAX_ITER = 2000
const PROGRESS_EVERY = 5
const TIMESTAMP_FORMAT = dateformat"yyyy-mm-ddTHH:MM:SS.sssZ"

length(ARGS) == 2 || error("usage: julia tfim_mf.jl <L> <output.json>")
L = parse(Int, ARGS[1])
output_path = ARGS[2]
L >= 4 || error("L must be at least 4")

println("setup L=$L J=$J h=$H PBC=true alpha=$ALPHA order_tol=$ORDER_TOL energy_tol=$ENERGY_TOL threads=$(nthreads())")
flush(stdout)

function run_seed!(m, mnew, seed_name)
    if seed_name == "pm"
        fill!(m, 0.0)
    elseif seed_name == "fm_plus"
        fill!(m, 0.9)
    elseif seed_name == "fm_minus"
        fill!(m, -0.9)
    elseif seed_name == "neel"
        @threads :static for i in eachindex(m)
            m[i] = isodd(i) ? 0.9 : -0.9
        end
    else
        error("unknown seed $seed_name")
    end

    thread_delta = zeros(Float64, nthreads())
    thread_bond = zeros(Float64, nthreads())
    thread_x = zeros(Float64, nthreads())
    previous_energy = Inf
    energy = Inf
    delta = Inf
    delta_energy = Inf

    for iteration in 1:MAX_ITER
        fill!(thread_delta, 0.0)
        @threads :static for i in eachindex(m)
            left = i == 1 ? L : i - 1
            right = i == L ? 1 : i + 1
            bz = J * (m[left] + m[right])
            mnew[i] = bz / sqrt(bz * bz + H * H)
            tid = threadid()
            thread_delta[tid] = max(thread_delta[tid], abs(mnew[i] - m[i]))
        end
        delta = maximum(thread_delta)

        fill!(thread_bond, 0.0)
        fill!(thread_x, 0.0)
        @threads :static for i in eachindex(m)
            right = i == L ? 1 : i + 1
            tid = threadid()
            thread_bond[tid] += mnew[i] * mnew[right]
            thread_x[tid] += sqrt(max(0.0, 1.0 - mnew[i] * mnew[i]))
            m[i] = (1.0 - ALPHA) * m[i] + ALPHA * mnew[i]
        end
        energy = (-J * sum(thread_bond) - H * sum(thread_x)) / L
        delta_energy = abs(energy - previous_energy)

        if iteration == 1 || iteration % PROGRESS_EVERY == 0 || (delta < ORDER_TOL && delta_energy < ENERGY_TOL)
            @printf("progress seed=%s iter=%d e0=%.16g order_delta=%.6e energy_delta=%.6e\n",
                    seed_name, iteration, energy, delta, delta_energy)
            flush(stdout)
        end
        if delta < ORDER_TOL && delta_energy < ENERGY_TOL
            mean_m = sum(mnew) / L
            mean_abs_m = sum(abs, mnew) / L
            return (seed=seed_name, converged=true, iterations=iteration, energy=energy,
                    order_delta=delta, energy_delta=delta_energy, mean_m=mean_m,
                    mean_abs_m=mean_abs_m)
        end
        previous_energy = energy
    end

    mean_m = sum(mnew) / L
    mean_abs_m = sum(abs, mnew) / L
    return (seed=seed_name, converged=false, iterations=MAX_ITER, energy=energy,
            order_delta=delta, energy_delta=delta_energy, mean_m=mean_m,
            mean_abs_m=mean_abs_m)
end

started = now(UTC)
started_ns = time_ns()
m = Vector{Float64}(undef, L)
mnew = similar(m)
seed_names = ["pm", "fm_plus", "fm_minus", "neel"]
solutions = [run_seed!(m, mnew, seed) for seed in seed_names]
all(solution.converged for solution in solutions) || error("one or more SCF seeds failed to converge")
best = solutions[argmin(solution.energy for solution in solutions)]
runtime_s = (time_ns() - started_ns) / 1.0e9
ended = now(UTC)

mkpath(dirname(output_path))
open(output_path, "w") do io
    println(io, "{")
    println(io, "  \"status\": \"ok\",")
    println(io, "  \"L\": $L,")
    println(io, "  \"J\": $J,")
    println(io, "  \"h\": $H,")
    println(io, "  \"pbc\": true,")
    println(io, "  \"threads\": $(nthreads()),")
    println(io, "  \"alpha\": $ALPHA,")
    println(io, "  \"order_tol\": $ORDER_TOL,")
    println(io, "  \"energy_tol\": $ENERGY_TOL,")
    @printf(io, "  \"runtime_s\": %.9g,\n", runtime_s)
    println(io, "  \"started\": \"$(Dates.format(started, TIMESTAMP_FORMAT))\",")
    println(io, "  \"ended\": \"$(Dates.format(ended, TIMESTAMP_FORMAT))\",")
    println(io, "  \"selected_seed\": \"$(best.seed)\",")
    @printf(io, "  \"e0_per_site\": %.17g,\n", best.energy)
    @printf(io, "  \"mean_mz\": %.17g,\n", best.mean_m)
    @printf(io, "  \"mean_abs_mz\": %.17g,\n", best.mean_abs_m)
    @printf(io, "  \"order_delta\": %.17g,\n", best.order_delta)
    @printf(io, "  \"energy_delta\": %.17g,\n", best.energy_delta)
    println(io, "  \"iterations\": $(best.iterations),")
    println(io, "  \"limit_h0_e0\": -1.0,")
    println(io, "  \"limit_J0_e0\": -1.0,")
    println(io, "  \"solutions\": [")
    for (index, solution) in enumerate(solutions)
        @printf(io, "    {\"seed\": \"%s\", \"converged\": %s, \"iterations\": %d, \"energy\": %.17g, \"order_delta\": %.17g, \"energy_delta\": %.17g, \"mean_m\": %.17g, \"mean_abs_m\": %.17g}%s\n",
                solution.seed, solution.converged ? "true" : "false", solution.iterations,
                solution.energy, solution.order_delta, solution.energy_delta,
                solution.mean_m, solution.mean_abs_m, index == length(solutions) ? "" : ",")
    end
    println(io, "  ]")
    println(io, "}")
end

@printf("completed L=%d selected_seed=%s e0=%.16g mean_abs_mz=%.16g runtime_s=%.6f\n",
        L, best.seed, best.energy, best.mean_abs_m, runtime_s)
flush(stdout)
