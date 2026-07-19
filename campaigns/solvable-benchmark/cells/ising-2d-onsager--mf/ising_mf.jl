using Dates
using Printf
using Base.Threads

const J = 1.0
const TEMPERATURE = 2.0
const BETA = inv(TEMPERATURE)
const COORDINATION = 4
const ALPHA = 0.3
const ORDER_TOL = 1.0e-8
const FREE_ENERGY_TOL = 1.0e-10
const MAX_ITER = 2000
const PROGRESS_EVERY = 5

length(ARGS) == 2 || error("usage: julia ising_mf.jl <L> <output.json>")
const L = parse(Int, ARGS[1])
output_path = ARGS[2]
L >= 4 || error("L must be at least 4")
const N = Base.checked_mul(L, L)

println("setup L=$L N=$N J=$J T=$TEMPERATURE PBC=true alpha=$ALPHA order_tol=$ORDER_TOL free_energy_tol=$FREE_ENERGY_TOL threads=$(nthreads())")
flush(stdout)

function initialize!(m, seed)
    if seed == "pm"
        fill!(m, 0.0)
    elseif seed == "fm_plus"
        fill!(m, 0.9)
    elseif seed == "fm_minus"
        fill!(m, -0.9)
    elseif seed == "neel"
        @threads :static for y in axes(m, 2)
            @inbounds for x in axes(m, 1)
                m[x, y] = iseven(x + y) ? 0.9 : -0.9
            end
        end
    elseif seed == "stripe"
        @threads :static for y in axes(m, 2)
            value = iseven(y) ? 0.9 : -0.9
            @inbounds for x in axes(m, 1)
                m[x, y] = value
            end
        end
    else
        error("unknown seed $seed")
    end
end

function metrics(m)
    thread_bond = zeros(Float64, nthreads())
    thread_logz = zeros(Float64, nthreads())
    thread_m = zeros(Float64, nthreads())
    thread_abs_m = zeros(Float64, nthreads())
    @threads :static for y in axes(m, 2)
        ym = y == 1 ? L : y - 1
        yp = y == L ? 1 : y + 1
        tid = threadid()
        @inbounds for x in axes(m, 1)
            xm = x == 1 ? L : x - 1
            xp = x == L ? 1 : x + 1
            value = m[x, y]
            field = J * (m[xm, y] + m[xp, y] + m[x, ym] + m[x, yp])
            thread_bond[tid] += value * (m[xp, y] + m[x, yp])
            thread_logz[tid] += log(2.0 * cosh(BETA * field))
            thread_m[tid] += value
            thread_abs_m[tid] += abs(value)
        end
    end
    bond = sum(thread_bond)
    free_energy = (J * bond - TEMPERATURE * sum(thread_logz)) / N
    internal_energy = -J * bond / N
    return (free_energy=free_energy, internal_energy=internal_energy,
            mean_m=sum(thread_m) / N, mean_abs_m=sum(thread_abs_m) / N)
end

function run_seed!(m, mnew, seed)
    initialize!(m, seed)
    previous_free_energy = Inf
    free_energy_delta = Inf
    order_delta = Inf
    state = metrics(m)

    for iteration in 1:MAX_ITER
        thread_delta = zeros(Float64, nthreads())
        @threads :static for y in axes(m, 2)
            ym = y == 1 ? L : y - 1
            yp = y == L ? 1 : y + 1
            tid = threadid()
            local_delta = 0.0
            @inbounds for x in axes(m, 1)
                xm = x == 1 ? L : x - 1
                xp = x == L ? 1 : x + 1
                field = J * (m[xm, y] + m[xp, y] + m[x, ym] + m[x, yp])
                value = tanh(BETA * field)
                mnew[x, y] = value
                local_delta = max(local_delta, abs(value - m[x, y]))
            end
            thread_delta[tid] = max(thread_delta[tid], local_delta)
        end
        order_delta = maximum(thread_delta)
        state = metrics(mnew)
        free_energy_delta = abs(state.free_energy - previous_free_energy)

        if iteration == 1 || iteration % PROGRESS_EVERY == 0 ||
                (order_delta < ORDER_TOL && free_energy_delta < FREE_ENERGY_TOL)
            @printf("PROGRESS seed=%s iter=%d free_energy=%.16g internal_energy=%.16g abs_m=%.16g order_delta=%.6e free_energy_delta=%.6e\n",
                    seed, iteration, state.free_energy, state.internal_energy,
                    state.mean_abs_m, order_delta, free_energy_delta)
            flush(stdout)
        end
        if order_delta < ORDER_TOL && free_energy_delta < FREE_ENERGY_TOL
            return merge((seed=seed, converged=true, iterations=iteration,
                          order_delta=order_delta, free_energy_delta=free_energy_delta), state)
        end

        @threads :static for index in eachindex(m)
            @inbounds m[index] = (1.0 - ALPHA) * m[index] + ALPHA * mnew[index]
        end
        previous_free_energy = state.free_energy
    end

    return merge((seed=seed, converged=false, iterations=MAX_ITER,
                  order_delta=order_delta, free_energy_delta=free_energy_delta), state)
end

started = now(UTC)
started_ns = time_ns()
m = Matrix{Float64}(undef, L, L)
mnew = similar(m)
seed_names = ["pm", "fm_plus", "fm_minus", "neel", "stripe"]
solutions = [run_seed!(m, mnew, seed) for seed in seed_names]
all(solution.converged for solution in solutions) || error("one or more SCF seeds failed to converge")
best = solutions[argmin(solution.free_energy for solution in solutions)]
runtime_s = (time_ns() - started_ns) / 1.0e9
ended = now(UTC)
tc_mf = COORDINATION * J

mkpath(dirname(output_path))
open(output_path, "w") do io
    println(io, "{")
    println(io, "  \"status\": \"ok\",")
    println(io, "  \"L\": $L,")
    println(io, "  \"N\": $N,")
    println(io, "  \"J\": $J,")
    println(io, "  \"temperature\": $TEMPERATURE,")
    println(io, "  \"pbc\": true,")
    println(io, "  \"threads\": $(nthreads()),")
    println(io, "  \"alpha\": $ALPHA,")
    println(io, "  \"order_tol\": $ORDER_TOL,")
    println(io, "  \"free_energy_tol\": $FREE_ENERGY_TOL,")
    @printf(io, "  \"runtime_s\": %.17g,\n", runtime_s)
    println(io, "  \"started\": \"$(string(started))\",")
    println(io, "  \"ended\": \"$(string(ended))\",")
    println(io, "  \"selected_seed\": \"$(best.seed)\",")
    @printf(io, "  \"free_energy_per_site\": %.17g,\n", best.free_energy)
    @printf(io, "  \"internal_energy_per_site\": %.17g,\n", best.internal_energy)
    @printf(io, "  \"magnetization\": %.17g,\n", abs(best.mean_m))
    @printf(io, "  \"mean_abs_magnetization\": %.17g,\n", best.mean_abs_m)
    @printf(io, "  \"tc_mf\": %.17g,\n", tc_mf)
    @printf(io, "  \"order_delta\": %.17g,\n", best.order_delta)
    @printf(io, "  \"free_energy_delta\": %.17g,\n", best.free_energy_delta)
    println(io, "  \"iterations\": $(best.iterations),")
    println(io, "  \"limit_T0_internal_energy\": -2.0,")
    println(io, "  \"limit_Tinf_internal_energy\": 0.0,")
    println(io, "  \"solutions\": [")
    for (index, solution) in enumerate(solutions)
        @printf(io, "    {\"seed\": \"%s\", \"converged\": %s, \"iterations\": %d, \"free_energy\": %.17g, \"internal_energy\": %.17g, \"mean_m\": %.17g, \"mean_abs_m\": %.17g, \"order_delta\": %.17g, \"free_energy_delta\": %.17g}%s\n",
                solution.seed, solution.converged ? "true" : "false", solution.iterations,
                solution.free_energy, solution.internal_energy, solution.mean_m,
                solution.mean_abs_m, solution.order_delta, solution.free_energy_delta,
                index == length(solutions) ? "" : ",")
    end
    println(io, "  ]")
    println(io, "}")
end

@printf("COMPLETED L=%d selected_seed=%s free_energy=%.16g internal_energy=%.16g magnetization=%.16g tc_mf=%.16g runtime_s=%.6f\n",
        L, best.seed, best.free_energy, best.internal_energy, abs(best.mean_m), tc_mf, runtime_s)
flush(stdout)
