#!/usr/bin/env python3
"""Local bug-gate: build the exact D=2 toric-code ground-state PEPS tensor and
verify by exact finite-torus contraction that it is the toric-code ground state.

Toric code  H = -sum_v A_v - sum_p B_p  on an LxL square-lattice torus, qubits
on edges (2 per vertex: h = east edge, v = north edge).  The ground state is the
equal superposition of Z2 coboundaries s = d(phi); it is an EXACT D=2 PEPS.

Coarse-grained iPEPS (1x1 unit cell, d=4, D=2): one rank-5 tensor per vertex,
physical index p = 2*s_h + s_v (the vertex's two edge-qubits), virtual legs
N,E,S,W in {0,1}.  W and S legs carry the site's own Z2 variable phi; E and N
legs read the neighbours' phi.  Then
    s_h = phi_self XOR phi_east  = W XOR E
    s_v = phi_self XOR phi_north = W XOR N
so the local tensor is the 0/1 tensor
    T[p; N,E,S,W] = 1  iff  (W==S) and (p>>1 == W^E) and (p&1 == W^N).

This script contracts an LxL torus of T EXACTLY (brute force over the 2*L^2 bond
variables), builds the resulting many-qubit state, and checks <A_v>, <B_p>, and
the energy against the oracle value E0 = -2 L^2  (per site -2, per qubit -1).
Pure numpy, no PEPSKit -- a construction sanity gate, not the benchmark run.
"""
import itertools
import numpy as np

D = 2  # virtual bond dimension


def build_tensor():
    """T[p, N, E, S, W], p in 0..3, legs in 0..1."""
    T = np.zeros((4, D, D, D, D))
    for p in range(4):
        s_h, s_v = p >> 1, p & 1
        for N in range(D):
            for E in range(D):
                for S in range(D):
                    for W in range(D):
                        if W == S and s_h == (W ^ E) and s_v == (W ^ N):
                            T[p, N, E, S, W] = 1.0
    return T


def torus_state(L):
    """Exact wavefunction of the LxL torus of T, as a dense vector over the
    2*L^2 physical qubits.  Brute force over horizontal/vertical bond configs.

    Qubit global index: h-qubit of vertex (x,y) -> 2*(y*L+x), v-qubit -> 2*(y*L+x)+1.
    Bonds: Hb[x,y] on edge (x,y)-(x+1,y) = site(x,y).E = site(x+1,y).W ;
           Vb[x,y] on edge (x,y)-(x,y+1) = site(x,y).N = site(x,y+1).S .
    """
    nq = 2 * L * L
    psi = np.zeros(1 << nq)
    idx = lambda x, y: (y % L) * L + (x % L)
    nbonds = 2 * L * L  # L^2 horizontal + L^2 vertical
    for bits in range(1 << nbonds):
        Hb = [[(bits >> (idx(x, y))) & 1 for x in range(L)] for y in range(L)]
        Vb = [[(bits >> (L * L + idx(x, y))) & 1 for x in range(L)] for y in range(L)]
        conf = 0
        ok = True
        for y in range(L):
            for x in range(L):
                Wl = Hb[y][(x - 1) % L]   # W-leg = Hb[x-1,y]
                El = Hb[y][x]             # E-leg = Hb[x,y]
                Sl = Vb[(y - 1) % L][x]   # S-leg = Vb[x,y-1]
                Nl = Vb[y][x]             # N-leg = Vb[x,y]
                if Wl != Sl:              # constraint W==S (both carry phi_self)
                    ok = False
                    break
                s_h = Wl ^ El
                s_v = Wl ^ Nl
                q = idx(x, y)
                if s_h:
                    conf |= 1 << (2 * q)
                if s_v:
                    conf |= 1 << (2 * q + 1)
            if not ok:
                break
        if ok:
            psi[conf] += 1.0
    n = np.linalg.norm(psi)
    assert n > 0, "empty state -- tensor construction bug"
    return psi / n, nq


def stab_expectation(psi, L, nq):
    """<A_v> and <B_p> (averaged over all v, p) on the torus state."""
    idx = lambda x, y: (y % L) * L + (x % L)
    qh = lambda x, y: 2 * idx(x, y)       # h-qubit (east edge of vertex)
    qv = lambda x, y: 2 * idx(x, y) + 1   # v-qubit (north edge of vertex)
    dim = 1 << nq

    def apply_X(psi, qubits):
        flip = 0
        for q in qubits:
            flip |= 1 << q
        return psi[np.arange(dim) ^ flip]

    def apply_Z(psi, qubits):
        mask = 0
        for q in qubits:
            mask |= 1 << q
        signs = np.array([-1.0 if bin(i & mask).count("1") & 1 else 1.0
                          for i in range(dim)])
        return signs * psi

    Avs, Bps = [], []
    for y in range(L):
        for x in range(L):
            # star A_v at vertex (x,y): edges E,W (h of x,y and x-1,y), N,S (v of x,y and x,y-1)
            Av = [qh(x, y), qh(x - 1, y), qv(x, y), qv(x, y - 1)]
            Avs.append(float(psi @ apply_X(psi, Av)))
            # plaquette B_p (SW corner (x,y)): edges h of (x,y),(x,y+1) and v of (x,y),(x+1,y)
            Bp = [qh(x, y), qh(x, y + 1), qv(x, y), qv(x + 1, y)]
            Bps.append(float(psi @ apply_Z(psi, Bp)))
    return np.array(Avs), np.array(Bps)


if __name__ == "__main__":
    T = build_tensor()
    print(f"tensor nonzeros = {int(T.sum())} (expect 8)")
    for L in (2, 3):
        psi, nq = torus_state(L)
        Av, Bp = stab_expectation(psi, L, nq)
        E = -Av.sum() - Bp.sum()
        E_oracle = -2 * L * L
        print(f"L={L}: <A_v>={Av.mean():.12f} (min {Av.min():.12f}), "
              f"<B_p>={Bp.mean():.12f} (min {Bp.min():.12f})")
        print(f"      E={E:.10f}  oracle={E_oracle}  "
              f"E/qubit={E/nq:.10f} (oracle -1)  "
              f"rel_err={abs(E - E_oracle)/abs(E_oracle):.2e}")
