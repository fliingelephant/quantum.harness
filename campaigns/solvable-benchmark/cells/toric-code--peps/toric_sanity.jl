# toric_sanity.jl -- validate the expectation_value machinery + operator/space
# setup on a TRIVIAL product state |0...0> (every qubit |0>), d=4, D=1.
# Expect <Zh>=<Zv>=+1, <Xh>=0, and a 3-site Zh(x)Zh(x)Zh = +1.
using LinearAlgebra
using TensorKit, PEPSKit
BLAS.set_num_threads(1)

const P = ComplexSpace(4)
const sx = ComplexF64[0 1; 1 0]; const sz = ComplexF64[1 0; 0 -1]; const I2 = ComplexF64[1 0; 0 1]
Xh = kron(sx, I2); Zh = kron(sz, I2); Zv = kron(I2, sz); Zhv = kron(sz, sz)

# product state |p=0> = |s_h=0, s_v=0> per site, virtual dim 1
function prod_state()
    d1 = ComplexSpace(1)
    data = zeros(ComplexF64, 4, 1, 1, 1, 1); data[1, 1, 1, 1, 1] = 1.0
    return InfinitePEPS(TensorMap(data, P ← d1 ⊗ d1 ⊗ d1' ⊗ d1'))
end

function measure(psi, env, pairs)
    inds = Tuple(CartesianIndex(p[1]...) for p in pairs)
    M = reduce(kron, [p[2] for p in pairs])
    n = length(pairs); sp = ntuple(_ -> P, n)
    O = TensorMap(M, prod(sp), prod(sp))
    return real(expectation_value(psi, LocalOperator(fill(P, 1, 1), inds => O), env))
end

function main()
    psi = prod_state()
    env, = leading_boundary(CTMRGEnv(psi, ComplexSpace(1)), psi; tol = 1e-12, maxiter = 100, verbosity = 0)
    println("norm = ", network_value(psi, env))
    println("<Zh>@(1,1)          = ", measure(psi, env, [((1, 1), Zh)]), "   (expect +1)")
    println("<Zv>@(1,1)          = ", measure(psi, env, [((1, 1), Zv)]), "   (expect +1)")
    println("<Xh>@(1,1)          = ", measure(psi, env, [((1, 1), Xh)]), "   (expect  0)")
    println("<Zhv>@(1,1)         = ", measure(psi, env, [((1, 1), Zhv)]), "   (expect +1)")
    println("<Zh Zh> (1,1)(1,2)  = ", measure(psi, env, [((1, 1), Zh), ((1, 2), Zh)]), "   (expect +1)")
    println("<Zh Zh Zh> L-shape  = ", measure(psi, env, [((1, 1), Zh), ((1, 2), Zh), ((2, 1), Zh)]), "   (expect +1)")
    println("<Zh Zhv Zv> L-shape = ", measure(psi, env, [((1, 1), Zh), ((2, 1), Zhv), ((2, 2), Zv)]), "   (expect +1)")
end

main()
