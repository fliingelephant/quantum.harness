using Dates
using JSON
using LinearAlgebra
using Random
using TensorKit, PEPSKit
using QuadGK

timestamp() = Dates.format(Dates.now(Dates.UTC), dateformat"yyyy-mm-ddTHH:MM:SSZ")

function classical_ising(; beta, J = 1.0)
    K = beta * J
    t = ComplexF64[exp(K) exp(-K); exp(-K) exp(K)]
    r = eigen(t)
    nt = r.vectors * sqrt(Diagonal(r.values)) * r.vectors

    delta = zeros(2, 2, 2, 2)
    delta[1, 1, 1, 1] = 1
    delta[2, 2, 2, 2] = 1
    @tensor o[-1 -2; -3 -4] := delta[3 4; 2 1] * nt[-3; 3] * nt[-4; 4] * nt[-2; 2] * nt[-1; 1]

    magnetization = copy(delta)
    magnetization[2, 2, 2, 2] *= -1
    @tensor m[-1 -2; -3 -4] := magnetization[1 2; 3 4] * nt[-1; 1] * nt[-2; 2] * nt[-3; 3] * nt[-4; 4]

    bond_energy_weight = ComplexF64[
        -J * exp(K) J * exp(-K)
        J * exp(-K) -J * exp(K)
    ]
    bond_energy = transpose(inv(nt)) * transpose(bond_energy_weight)
    @tensor e_hor[-1 -2; -3 -4] :=
        delta[1 2; 3 4] * nt[-1; 1] * nt[-2; 2] * nt[-3; 3] * bond_energy[-4; 4]
    @tensor e_vert[-1 -2; -3 -4] :=
        delta[1 2; 3 4] * nt[-1; 1] * nt[-2; 2] * bond_energy[-3; 3] * nt[-4; 4]

    tensor_space = ℂ^2 ⊗ ℂ^2 ← ℂ^2 ⊗ ℂ^2
    return TensorMap(o, tensor_space), TensorMap(m, tensor_space), TensorMap(e_hor + e_vert, tensor_space)
end

function tiny_network_check(O, E, beta; J = 1.0, L = 2)
    local_tensor = reshape(copy(getfield(O, :data)), 2, 2, 2, 2)
    energy_tensor = reshape(copy(getfield(E, :data)), 2, 2, 2, 2)
    tensor_z = 0.0
    tensor_e = 0.0
    for mask in 0:(2^(2 * L * L) - 1)
        bonds = ntuple(i -> 1 + ((mask >> (i - 1)) & 1), 2 * L * L)
        weight = 1.0 + 0.0im
        energy_weight = 1.0 + 0.0im
        for y in 1:L, x in 1:L
            horizontal = (y - 1) * L + x
            horizontal_left = (y - 1) * L + mod1(x - 1, L)
            vertical = L * L + (y - 1) * L + x
            vertical_down = L * L + (mod1(y - 1, L) - 1) * L + x
            indices = (
                bonds[horizontal_left], bonds[vertical],
                bonds[horizontal], bonds[vertical_down],
            )
            weight *= local_tensor[indices...]
            energy_weight *= (x == 1 && y == 1 ? energy_tensor : local_tensor)[indices...]
        end
        tensor_z += real(weight)
        tensor_e += real(energy_weight)
    end

    spin_z = 0.0
    spin_e = 0.0
    for mask in 0:(2^(L * L) - 1)
        spins = ntuple(i -> ((mask >> (i - 1)) & 1) == 0 ? -1 : 1, L * L)
        bond_sum = 0
        for y in 1:L, x in 1:L
            site = (y - 1) * L + x
            right = (y - 1) * L + mod1(x + 1, L)
            up = (mod1(y + 1, L) - 1) * L + x
            bond_sum += spins[site] * (spins[right] + spins[up])
        end
        spin_weight = exp(beta * J * bond_sum)
        spin_z += spin_weight
        spin_e += -J * bond_sum * spin_weight / (L * L)
    end
    tensor_energy = tensor_e / tensor_z
    spin_energy = spin_e / spin_z
    return (
        abs(tensor_z - spin_z) / abs(spin_z), tensor_z, spin_z,
        tensor_energy, spin_energy, abs(tensor_energy - spin_energy),
    )
end

length(ARGS) == 3 || error("usage: peps_ising.jl RUN_SPEC TASK_INDEX OUTPUT_DIR")
run_spec = JSON.parsefile(ARGS[1])
task_index = parse(Int, ARGS[2])
output_dir = ARGS[3]
cell = run_spec["cells"][task_index]
settings = run_spec["settings"]
chi_env = Int(cell["params"]["chi_env"])
tol = Float64(settings["tol"])
maxiter = Int(settings["maxiter"])
remedy_maxiter = Int(settings["remedy_maxiter"])
J = Float64(settings["J"])
oracle = settings["oracle"]
mkpath(output_dir)
output_path = joinpath(output_dir, "observables.tsv")

open(output_path, "w") do io
    println(io, join([
        "chi_env", "T", "free_energy", "oracle_free_energy", "free_energy_rel_err",
        "magnetization_abs", "oracle_magnetization", "magnetization_rel_err",
        "internal_energy_per_site", "oracle_internal_energy", "internal_energy_rel_err",
        "thermo_internal_energy_per_site", "thermo_internal_energy_rel_err",
        "ctmrg_residual", "ctmrg_iterations", "maxiter_used", "converged",
        "truncation_error", "condition_number",
        "wall_s", "tiny_tensor_rel_err", "tiny_tensor_Z", "tiny_spin_Z",
        "tiny_energy_tensor", "tiny_energy_spin", "tiny_energy_abs_err"
    ], '\t'))
    flush(io)

    free_energy_by_temperature = Dict{Float64, Float64}()
    previous_environment = nothing
    for (temperature_index, exact) in enumerate(oracle)
        temperature = Float64(exact["T"])
        beta = 1 / temperature
        Random.seed!(234923 + 1009 * chi_env + temperature_index)
        O, M, E = classical_ising(; beta, J)
        tiny_rel_err, tiny_tensor_z, tiny_spin_z, tiny_energy_tensor, tiny_energy_spin,
            tiny_energy_abs_err = tiny_network_check(O, E, beta; J)
        tiny_rel_err <= 1.0e-12 || error("2x2 local tensor check failed at T=$temperature: rel_err=$tiny_rel_err")
        tiny_energy_abs_err <= 1.0e-12 || error(
            "2x2 energy insertion check failed at T=$temperature: abs_err=$tiny_energy_abs_err"
        )
        Z = InfinitePartitionFunction(O)
        if isnothing(previous_environment)
            env0 = CTMRGEnv(Z, ComplexSpace(chi_env))
            initialization = "deterministic_random"
        else
            env0 = previous_environment
            initialization = "previous_temperature"
        end
        println("PROGRESS t=$(timestamp()) stage=ctmrg_start chi_env=$chi_env T=$temperature maxiter=$remedy_maxiter initialization=$initialization")
        flush(stdout)
        started = time()
        env, info = leading_boundary(env0, Z; tol, maxiter = remedy_maxiter, verbosity = 3)
        previous_environment = env
        wall_s = time() - started
        lambda = real(network_value(Z, env))
        magnetization_abs = abs(real(expectation_value(Z, (1, 1) => M, env)))
        internal_energy = real(expectation_value(Z, (1, 1) => E, env))
        free_energy = -log(abs(lambda)) / beta
        free_energy_by_temperature[round(temperature; digits = 6)] = free_energy
        oracle_f = Float64(exact["free_energy"])
        oracle_m = Float64(exact["magnetization"])
        oracle_e = Float64(exact["internal_energy"])
        f_rel = abs(free_energy - oracle_f) / abs(oracle_f)
        m_rel = oracle_m == 0 ? NaN : abs(magnetization_abs - oracle_m) / abs(oracle_m)
        e_rel = abs(internal_energy - oracle_e) / abs(oracle_e)
        if temperature == 2.0
            delta_temperature = Float64(settings["thermo_delta_T"])
            derivative = (
                free_energy_by_temperature[round(temperature + delta_temperature; digits = 6)] -
                free_energy_by_temperature[round(temperature - delta_temperature; digits = 6)]
            ) / (2 * delta_temperature)
            thermo_internal_energy = free_energy - temperature * derivative
            thermo_e_rel = abs(thermo_internal_energy - oracle_e) / abs(oracle_e)
        else
            thermo_internal_energy = NaN
            thermo_e_rel = NaN
        end
        println(io, join([
            chi_env, repr(temperature), repr(free_energy), repr(oracle_f), repr(f_rel),
            repr(magnetization_abs), repr(oracle_m), repr(m_rel),
            repr(internal_energy), repr(oracle_e), repr(e_rel),
            repr(thermo_internal_energy), repr(thermo_e_rel),
            "NaN", -1, remedy_maxiter, false,
            repr(Float64(info.truncation_error)), repr(Float64(info.condition_number)),
            repr(wall_s), repr(tiny_rel_err), repr(tiny_tensor_z), repr(tiny_spin_z),
            repr(tiny_energy_tensor), repr(tiny_energy_spin), repr(tiny_energy_abs_err)
        ], '\t'))
        flush(io)
        println("PROGRESS t=$(timestamp()) stage=observable chi_env=$chi_env T=$temperature u=$internal_energy oracle_u=$oracle_e rel_err=$e_rel thermo_u=$thermo_internal_energy thermo_rel_err=$thermo_e_rel truncation_error=$(info.truncation_error) wall_s=$wall_s")
        flush(stdout)
    end
end
println("PROGRESS t=$(timestamp()) stage=curve_complete chi_env=$chi_env output=$output_path")
flush(stdout)
