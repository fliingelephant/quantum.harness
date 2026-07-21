using StochasticSeriesExpansion, LinearAlgebra
s2 = sqrt(2.0)
Sz = Float64[1 0 0; 0 0 0; 0 0 -1]
Sp = Float64[0 s2 0; 0 0 s2; 0 0 0]
Sm = Matrix(Sp')
Sx = 0.5 * (Sp + Sm)
SyIm = 0.5 * (Sp - Sm)
I3 = Matrix{Float64}(I, 3, 3)
Uz = Float64[-1 0 0; 0 1 0; 0 0 -1]
SS = kron(Sx, Sx) - kron(SyIm, SyIm) + kron(Sz, Sz)
h = SS + (1 / 3) * (SS * SS)
gauge(x) = kron(I3, Uz) * x * kron(I3, Uz)
for (lbl, hh) in (("AKLT ungauged", h), ("AKLT gauged", gauge(h)),
                  ("bilinear ungauged", SS), ("bilinear gauged", gauge(SS)))
    vd = StochasticSeriesExpansion.VertexData((3, 3), hh)
    println(lbl, ": #vertices=", length(vd.signs),
            "  #neg-sign=", count(<(0), vd.signs),
            "  #pos-sign=", count(>(0), vd.signs))
end
