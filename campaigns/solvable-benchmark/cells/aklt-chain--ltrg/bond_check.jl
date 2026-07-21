using LinearAlgebra
# Standalone check of the AKLT 2-site bond used by aklt_ltrg.jl (no ITensors).
const q = 3
pair_index(a, b) = b + q * (a - 1)
const SQRT2 = sqrt(2.0)
const SP = [0.0 SQRT2 0.0; 0.0 0.0 SQRT2; 0.0 0.0 0.0]
const SM = collect(transpose(SP))
const SZ = Diagonal([1.0, 0.0, -1.0])
const SS_BOND = 0.5 .* (kron(SP, SM) .+ kron(SM, SP)) .+ kron(Matrix(SZ), Matrix(SZ))
const H_BOND = SS_BOND .+ (1.0 / 3.0) .* (SS_BOND * SS_BOND)
const SZSZ_BOND = kron(Matrix(SZ), Matrix(SZ))

ev = sort(real(eigvals(Symmetric(H_BOND))))
println("AKLT bond eigenvalues (sorted): ", round.(ev, digits=6))
println("expected: 4x -0.666667, 5x +1.333333")
@assert maximum(abs.(ev .- vcat(fill(-2/3, 4), fill(4/3, 5)))) < 1e-10 "bad spectrum"
@assert norm(H_BOND - H_BOND') < 1e-12 "not Hermitian"
@assert norm(imag.(complex.(H_BOND))) < 1e-12 "not real"
# S.S eigenvalues should be {-2 (J=0,x1), -1 (J=1,x3), +1 (J=2,x5)}
evss = sort(real(eigvals(Symmetric(SS_BOND))))
println("S.S eigenvalues (sorted): ", round.(evss, digits=6))
@assert maximum(abs.(evss .- vcat([-2.0], fill(-1.0, 3), fill(1.0, 5)))) < 1e-10 "bad S.S"
# diag of SZSZ bond: m_a*m_b over pair basis
println("diag(SzSz bond): ", Int.(round.(diag(SZSZ_BOND))))
println("BOND_CHECK_OK")
