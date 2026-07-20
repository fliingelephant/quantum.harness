#!/usr/bin/env python3
"""Independent numpy contraction of the CTMRG 2x2-patch expectation values for
the toric-code D=2 PEPS with the exact SECTOR-GLUED chi=2 environment.

The toric-code PEPS is Z2-injective: the half-plane boundary functional is the
rank-2 coherent sum  B = sum_{c in 0,1} prod_bonds |v, v xor c>  (global sector
label c), NOT a product environment.  Exact environment used here:
    edge[chi, v_ket, v_bra, chi'] = delta_{chi,chi'} * delta_{v_bra, v_ket^chi}
    corner = delta_{chi,chi'}
Validated expectations (this script): patch(1) = 512; the true stabilizers
    star A_v  = Xhv@v * Xh@west(v) * Xv@south(v)  -> 1.0
    plaq B_p  = Zhv@v * Zh@north(v) * Zv@east(v)  -> 1.0
and wrong-orientation Pauli products -> 0.0 (as required in the toric GS).
"""
import numpy as np

D = 2


def build_T(d=D):
    T = np.zeros((4, d, d, d, d))
    for p in range(4):
        sh, sv = p >> 1, p & 1
        for N in range(d):
            for E in range(d):
                for S in range(d):
                    for W in range(d):
                        if W == S and sh == (W ^ E) and sv == (W ^ N):
                            T[p, N, E, S, W] = 1.0
    return T


sx = np.array([[0, 1], [1, 0]], float)
sz = np.array([[1, 0], [0, -1]], float)
i2 = np.eye(2)
Xh, Xv, Xhv = np.kron(sx, i2), np.kron(i2, sx), np.kron(sx, sx)
Zh, Zv, Zhv = np.kron(sz, i2), np.kron(i2, sz), np.kron(sz, sz)
I4 = np.eye(4)


def site(T, O):
    """Double-layer site tensor with operator O: legs (nN, eE, sS, wW) fused."""
    return np.einsum("pnesw,pq,qNESW->nNeEsSwW", T, O, T.conj()).reshape(4, 4, 4, 4)


def glued_edge():
    Eg = np.zeros((2, D, D, 2))
    for c in range(2):
        for v in range(D):
            Eg[c, v, v ^ c, c] = 1.0
    return Eg.reshape(2, 4, 2)


def patch(T, ops, Egf, Cg):
    """2x2 patch (rows 1-2, cols 1-2) ringed by 4 corners + 8 edges.

    Ring circulation and bond wiring match PEPSKit's generated patch network
    (corner NW glues the west chain end to the north chain start, etc.).
    """
    A = {k: site(T, v) for k, v in ops.items()}
    return np.einsum(
        "ab, bnc, cmd, de, epf, fqg, gh, hri, isj, jk, ktl, lua,"
        " nvwu, mpxv, wzst, xqrz ->",
        Cg, Egf, Egf, Cg, Egf, Egf, Cg, Egf, Egf, Cg, Egf, Egf,
        A[(1, 1)], A[(1, 2)], A[(2, 1)], A[(2, 2)],
        optimize=True,
    )


def main():
    T = build_T()
    Egf, Cg = glued_edge(), np.eye(2)
    base = {(1, 1): I4, (1, 2): I4, (2, 1): I4, (2, 2): I4}
    den = patch(T, base, Egf, Cg)
    print(f"patch(1) = {den:.6g} (expect 512)")
    cases = [
        # (label, ops, expected)  -- rows increase southward, cols eastward
        ("STAR true  Xhv@(1,2) Xh@(1,1)W Xv@(2,2)S",
         {(1, 1): Xh, (1, 2): Xhv, (2, 1): I4, (2, 2): Xv}, 1.0),
        ("STAR wrong Xhv@(2,2) Xh@(2,1)W Xv@(1,2)N",
         {(1, 1): I4, (1, 2): Xv, (2, 1): Xh, (2, 2): Xhv}, 0.0),
        ("PLAQ true  Zhv@(2,1) Zh@(1,1)N Zv@(2,2)E",
         {(1, 1): Zh, (1, 2): I4, (2, 1): Zhv, (2, 2): Zv}, 1.0),
        ("PLAQ wrong Zhv@(2,2) Zh@(1,2)N Zv@(2,1)W",
         {(1, 1): I4, (1, 2): Zh, (2, 1): Zv, (2, 2): Zhv}, 0.0),
    ]
    ok = True
    for lab, ops, want in cases:
        v = patch(T, ops, Egf, Cg) / den
        good = abs(v - want) < 1e-12
        ok &= good
        print(f"  {lab}: {v:.10f} (expect {want}) {'OK' if good else 'MISMATCH'}")
    print("patch_check", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()
