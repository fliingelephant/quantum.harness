# probe_fix.jl -- measure() rebuilt with TensorKit ⊗ (site-1-major, unambiguous)
# instead of kron (site-reversed under TensorKit's fusion). Glued env slot-(1,4).
using LinearAlgebra
using TensorKit, PEPSKit
BLAS.set_num_threads(1)
const P = ComplexSpace(4)
const V = ComplexSpace(2)
function toric_peps()
    data = zeros(ComplexF64, 4, 2, 2, 2, 2)
    for p in 0:3, N in 0:1, E in 0:1, S in 0:1, W in 0:1
        s_h = p >> 1; s_v = p & 1
        (W == S && s_h == xor(W, E) && s_v == xor(W, N)) && (data[p+1,N+1,E+1,S+1,W+1] = 1.0)
    end
    return InfinitePEPS(TensorMap(data, P ← V ⊗ V ⊗ V' ⊗ V'))
end
function glued_env(psi)
    env = CTMRGEnv(psi, ComplexSpace(2))
    for i in eachindex(env.corners)
        t = env.corners[i]
        a = zeros(ComplexF64, size(convert(Array, t))...); a[1,1] = 1.0; a[2,2] = 1.0
        env.corners[i] = TensorMap(a, space(t))
    end
    for i in eachindex(env.edges)
        t = env.edges[i]
        a = zeros(ComplexF64, size(convert(Array, t))...)
        for c in 0:1, v in 0:1; a[c+1, v+1, xor(v,c)+1, c+1] = 1.0; end
        env.edges[i] = TensorMap(a, space(t))
    end
    return env
end
const sx = ComplexF64[0 1; 1 0]; const sz = ComplexF64[1 0; 0 -1]; const I2 = ComplexF64[1 0; 0 1]
Xh = kron(sx,I2); Xv = kron(I2,sx); Xhv = kron(sx,sx)
Zh = kron(sz,I2); Zv = kron(I2,sz); Zhv = kron(sz,sz); I4 = kron(I2,I2)
function measure(psi, env, pairs)          # FIXED: ⊗ of single-site maps
    inds = Tuple(CartesianIndex(p[1]...) for p in pairs)
    O = reduce(⊗, [TensorMap(ComplexF64.(p[2]), P, P) for p in pairs])
    return real(expectation_value(psi, LocalOperator(fill(P, 1, 1), inds => O), env))
end
function main()
    psi = toric_peps(); env = glued_env(psi)
    println("id3    = ", round(measure(psi, env, [((2,2),I4),((2,1),I4),((1,2),I4)]); digits=12))
    println("Zh1    = ", round(measure(psi, env, [((2,2),Zh)]); digits=12))
    println("stWS   = ", round(measure(psi, env, [((2,2),Xhv),((2,1),Xh),((3,2),Xv)]); digits=12))
    println("stWN   = ", round(measure(psi, env, [((2,2),Xhv),((2,1),Xh),((1,2),Xv)]); digits=12))
    println("plNE   = ", round(measure(psi, env, [((2,2),Zhv),((1,2),Zh),((2,3),Zv)]); digits=12))
    println("plSE   = ", round(measure(psi, env, [((2,2),Zhv),((3,2),Zh),((2,3),Zv)]); digits=12))
    println("fix probe done")
end
main()
