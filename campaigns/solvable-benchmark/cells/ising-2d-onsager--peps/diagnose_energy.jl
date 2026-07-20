using JSON
using LinearAlgebra
using TensorKit

function classical_ising_tensors(beta; J = 1.0)
    K = beta * J
    t = ComplexF64[exp(K) exp(-K); exp(-K) exp(K)]
    r = eigen(t)
    nt = r.vectors * sqrt(Diagonal(r.values)) * r.vectors

    delta = zeros(2, 2, 2, 2)
    delta[1, 1, 1, 1] = 1
    delta[2, 2, 2, 2] = 1
    @tensor o[-1 -2; -3 -4] :=
        delta[3 4; 2 1] * nt[-3; 3] * nt[-4; 4] * nt[-2; 2] * nt[-1; 1]

    documented_factor = ComplexF64[-J J; J -J] .* nt
    @tensor documented_h[-1 -2; -3 -4] :=
        delta[1 2; 3 4] * nt[-1; 1] * nt[-2; 2] * nt[-3; 3] * documented_factor[-4; 4]
    @tensor documented_v[-1 -2; -3 -4] :=
        delta[1 2; 3 4] * nt[-1; 1] * nt[-2; 2] * documented_factor[-3; 3] * nt[-4; 4]

    bond_energy_weight = ComplexF64[-J * exp(K) J * exp(-K); J * exp(-K) -J * exp(K)]
    validated_factor = transpose(inv(nt)) * transpose(bond_energy_weight)
    @tensor validated_h[-1 -2; -3 -4] :=
        delta[1 2; 3 4] * nt[-1; 1] * nt[-2; 2] * nt[-3; 3] * validated_factor[-4; 4]
    @tensor validated_v[-1 -2; -3 -4] :=
        delta[1 2; 3 4] * nt[-1; 1] * nt[-2; 2] * validated_factor[-3; 3] * nt[-4; 4]

    return o, documented_h + documented_v, validated_h + validated_v,
        norm(transpose(validated_factor) * nt - bond_energy_weight)
end

function tensor_expectation(O, E, L)
    tensor_z = 0.0
    tensor_e = 0.0
    for mask in 0:(2^(2 * L * L) - 1)
        bonds = ntuple(i -> 1 + ((mask >> (i - 1)) & 1), 2 * L * L)
        weight_z = 1.0 + 0.0im
        weight_e = 1.0 + 0.0im
        for y in 1:L, x in 1:L
            horizontal = (y - 1) * L + x
            horizontal_left = (y - 1) * L + mod1(x - 1, L)
            vertical = L * L + (y - 1) * L + x
            vertical_down = L * L + (mod1(y - 1, L) - 1) * L + x
            indices = (
                bonds[horizontal_left], bonds[vertical],
                bonds[horizontal], bonds[vertical_down],
            )
            weight_z *= O[indices...]
            weight_e *= (x == 1 && y == 1 ? E : O)[indices...]
        end
        tensor_z += real(weight_z)
        tensor_e += real(weight_e)
    end
    return tensor_e / tensor_z, tensor_z
end

function spin_expectation(beta, L; J = 1.0)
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
        weight = exp(beta * J * bond_sum)
        spin_z += weight
        spin_e += -J * bond_sum * weight / (L * L)
    end
    return spin_e / spin_z, spin_z
end

length(ARGS) == 1 || error("usage: diagnose_energy.jl OUTPUT_JSON")
results = []
for T in (1.5, 2.0, 3.0), L in (2, 3)
    O, E_documented, E_validated, factor_residual = classical_ising_tensors(1 / T)
    documented, tensor_z = tensor_expectation(O, E_documented, L)
    validated, _ = tensor_expectation(O, E_validated, L)
    direct, spin_z = spin_expectation(1 / T, L)
    push!(results, Dict(
        "T" => T,
        "L" => L,
        "direct_u" => direct,
        "documented_u" => documented,
        "documented_abs_err" => abs(documented - direct),
        "validated_u" => validated,
        "validated_abs_err" => abs(validated - direct),
        "factor_equation_residual" => factor_residual,
        "partition_rel_err" => abs(tensor_z - spin_z) / abs(spin_z),
    ))
    println(
        "PROGRESS diagnostic T=$T L=$L direct=$direct documented=$documented ",
        "validated=$validated documented_abs_err=$(abs(documented - direct)) ",
        "validated_abs_err=$(abs(validated - direct))",
    )
    flush(stdout)
end
open(ARGS[1], "w") do io
    JSON.print(io, Dict("status" => "ok", "results" => results), 2)
    println(io)
end
