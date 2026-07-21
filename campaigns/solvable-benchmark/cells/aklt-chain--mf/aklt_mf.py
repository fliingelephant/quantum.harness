#!/usr/bin/env python3
"""AKLT spin-1 chain -- mean-field (variational product-state / Weiss SCF) benchmark.

Oracle operator (the reference convention, ORACLE.md):
    H = sum_bond [ S_i.S_j + (1/3)(S_i.S_j)^2 ] ,  spin-1, S^z basis {+1,0,-1}, PBC.
Exact ground energy per site e0 = -2/3 (VBS); each bond term = 2 P2 - 2/3 with
eigenvalues {-2/3 (spin-0), -2/3 (spin-1), +4/3 (spin-2)}.

Mean field = best site-product (Weiss) state |psi> = prod_i |phi_i>.  For a product
state the bond energy is closed form:
    <H_bond> = (5/6) m_A.m_B + (1/3) Tr(Q_A Q_B),
    m_a = <S_a>,  Q_ab = <(S_a S_b + S_b S_a)/2>  (real symmetric, Tr Q = 2).
This module (a) validates the 2-site operator against the oracle channel values,
(b) finds the GLOBAL product-state minimum by many random restarts over general
SU(3) single-site states for unit-cell periods p=1..4, (c) cross-checks the closed
form against the direct operator expectation, (d) runs a real-space molecular-field
SCF confirming the same minimum, and (e) checks the variational upper bound vs the
exact -2L/3 by dense ED at small L.
"""
import sys
import numpy as np
from numpy.linalg import eigh
from scipy.optimize import minimize

np.random.seed(0)

# ---- spin-1 local operators, S^z basis ordered (+1, 0, -1) (matches oracle.py) ----
_s2 = np.sqrt(2.0)
SP = np.array([[0, _s2, 0], [0, 0, _s2], [0, 0, 0]], complex)     # S^+
SM = SP.conj().T                                                  # S^-
SX = 0.5 * (SP + SM)
SY = 0.5j * (SM - SP)
SZ = np.diag([1.0, 0.0, -1.0]).astype(complex)
SVEC = [SX, SY, SZ]
I3 = np.eye(3, dtype=complex)


def two_site_H():
    """Oracle bond operator on 2 sites (9x9): S_i.S_j + (1/3)(S_i.S_j)^2."""
    SS = sum(np.kron(Sa, Sa) for Sa in SVEC)
    return SS + (1.0 / 3.0) * (SS @ SS)


H2 = two_site_H()


def site_moments(phi):
    """Return (m[3] real, Q[3,3] real symmetric) for a normalized spin-1 state phi."""
    phi = phi / np.linalg.norm(phi)
    m = np.array([np.vdot(phi, Sa @ phi).real for Sa in SVEC])
    Q = np.empty((3, 3))
    for a in range(3):
        for b in range(3):
            Sab = 0.5 * (SVEC[a] @ SVEC[b] + SVEC[b] @ SVEC[a])
            Q[a, b] = np.vdot(phi, Sab @ phi).real
    return m, Q


def bond_energy_direct(phiA, phiB):
    """<phiA (x) phiB | H2 | phiA (x) phiB>  (exact operator expectation)."""
    phiA = phiA / np.linalg.norm(phiA)
    phiB = phiB / np.linalg.norm(phiB)
    psi = np.kron(phiA, phiB)
    return np.vdot(psi, H2 @ psi).real


def bond_energy_closed(phiA, phiB):
    """Closed-form bond energy (5/6) m_A.m_B + (1/3) Tr(Q_A Q_B)."""
    mA, QA = site_moments(phiA)
    mB, QB = site_moments(phiB)
    return (5.0 / 6.0) * (mA @ mB) + (1.0 / 3.0) * np.sum(QA * QB)


def _unpack(x, p):
    """x: 6p reals -> list of p normalized complex spin-1 states."""
    states = []
    for j in range(p):
        seg = x[6 * j:6 * j + 6]
        phi = seg[0:3] + 1j * seg[3:6]
        states.append(phi / np.linalg.norm(phi))
    return states


def cell_energy_per_site(x, p):
    """Mean energy per site of a period-p product state (PBC on the p-cell)."""
    st = _unpack(x, p)
    e = sum(bond_energy_direct(st[j], st[(j + 1) % p]) for j in range(p))
    return e / p


def global_min(periods=(1, 2, 3, 4), n_restart=250):
    """Global product-state minimum via multistart L-BFGS-B over general SU(3) states."""
    best = {"e": np.inf}
    for p in periods:
        pbest = np.inf
        for _ in range(n_restart):
            x0 = np.random.randn(6 * p)
            res = minimize(cell_energy_per_site, x0, args=(p,), method="L-BFGS-B",
                           options={"maxiter": 2000, "ftol": 1e-14, "gtol": 1e-11})
            if res.fun < pbest:
                pbest = res.fun
            if res.fun < best["e"]:
                best = {"e": res.fun, "p": p, "x": res.x.copy()}
        print(f"  period p={p}: best e/site = {pbest:.12f}", flush=True)
    return best


# ---- real-space molecular-field SCF (the self-consistent Weiss loop) ----
def site_field_operator(phi_nbrs):
    """Effective single-site 3x3 Hamiltonian h = sum_nbr <phi_nbr| H2 |phi_nbr>_nbr,
    i.e. partial expectation of the bond operator over each neighbour's state."""
    h = np.zeros((3, 3), complex)
    H2t = H2.reshape(3, 3, 3, 3)  # indices (i_out, j_out, i_in, j_in)
    for phi in phi_nbrs:
        phi = phi / np.linalg.norm(phi)
        # trace over the neighbour (site j): h_{a,c} = sum_{b,d} conj(phi_b) H2[a,b,c,d] phi_d
        h += np.einsum('b,abcd,d->ac', phi.conj(), H2t, phi)
    return 0.5 * (h + h.conj().T)


def scf(L, seed="neel", pbc=True, tol=1e-12, maxit=500, mix=0.5):
    """Real-space Weiss SCF on an explicit L-site chain; returns (e_per_site, states)."""
    st = []
    for i in range(L):
        if seed == "neel":
            st.append(np.array([1, 0, 0], complex) if i % 2 == 0
                      else np.array([0, 0, 1], complex))
        elif seed == "nematic":
            st.append(np.array([0, 1, 0], complex))
        else:  # random
            v = np.random.randn(3) + 1j * np.random.randn(3)
            st.append(v / np.linalg.norm(v))
    st = [s / np.linalg.norm(s) for s in st]
    e_old = np.inf
    for it in range(maxit):
        new = []
        for i in range(L):
            nb = []
            if pbc or i > 0:
                nb.append(st[(i - 1) % L])
            if pbc or i < L - 1:
                nb.append(st[(i + 1) % L])
            h = site_field_operator(nb)
            w, v = eigh(h)
            g = v[:, 0]
            # linear mixing in state space (align phase first)
            old = st[i]
            g = g * np.exp(-1j * np.angle(np.vdot(old, g) + 1e-30))
            mixed = (1 - mix) * old + mix * g
            new.append(mixed / np.linalg.norm(mixed))
        st = new
        # energy per site
        nb_bonds = L if pbc else L - 1
        e = sum(bond_energy_direct(st[i], st[(i + 1) % L]) for i in range(nb_bonds)) / L
        if abs(e - e_old) < tol:
            break
        e_old = e
    return e, st, it + 1


# ---- dense ED of the oracle H at small L (variational-bound gate) ----
def ed_ground_energy(L, pbc=True):
    import scipy.sparse as sp
    from scipy.sparse.linalg import eigsh
    def op(o, i):
        mats = [sp.identity(3, format='csr', dtype=complex)] * L
        mats[i] = sp.csr_matrix(o)
        out = mats[0]
        for m in mats[1:]:
            out = sp.kron(out, m, format='csr')
        return out
    Sx = [op(SX, i) for i in range(L)]
    Sy = [op(SY, i) for i in range(L)]
    Sz = [op(SZ, i) for i in range(L)]
    H = 0
    for b in range(L if pbc else L - 1):
        i, j = b, (b + 1) % L
        SS = Sx[i] @ Sx[j] + Sy[i] @ Sy[j] + Sz[i] @ Sz[j]
        H = H + SS + (1.0 / 3.0) * (SS @ SS)
    w = eigsh(H, k=1, which='SA', return_eigenvectors=False)
    return float(w[0])


def main():
    E_ORACLE = -2.0 / 3.0
    print("=" * 70)
    print("AKLT chain x MF -- oracle operator H = sum[S.S + (1/3)(S.S)^2]")
    print("=" * 70)

    # (0) validate the 2-site operator vs oracle channel values {-2/3,-2/3,+4/3}
    ev = np.linalg.eigvalsh(H2)
    print(f"\n[gate0] H2 eigenvalues (should be -2/3 x5, -2/3? , +4/3 x5): "
          f"min={ev.min():.6f} max={ev.max():.6f}")
    # spin channels: dim(spin2)=5 -> +4/3 ; spin1=3, spin0=1 -> -2/3 (8-fold)
    n_hi = np.sum(np.isclose(ev, 4.0 / 3.0))
    n_lo = np.sum(np.isclose(ev, -2.0 / 3.0))
    print(f"        #(+4/3)={n_hi} (expect 5), #(-2/3)={n_lo} (expect 4)")
    assert n_hi == 5 and n_lo == 4, "2-site operator does NOT match oracle convention"
    print("        PASS: bond operator == oracle's 2 P2 - 2/3")

    # (1) closed-form vs direct operator (bug gate on the analytic anchor)
    maxdiff = 0.0
    for _ in range(2000):
        a = np.random.randn(3) + 1j * np.random.randn(3)
        b = np.random.randn(3) + 1j * np.random.randn(3)
        maxdiff = max(maxdiff, abs(bond_energy_direct(a, b) - bond_energy_closed(a, b)))
    print(f"\n[gate1] closed-form vs direct bond energy, max|diff| over 2000 "
          f"random states = {maxdiff:.2e}")
    assert maxdiff < 1e-10
    print("        PASS: <H_bond> = (5/6) m_A.m_B + (1/3) Tr(Q_A Q_B)")

    # (2) global product-state minimum
    print("\n[opt] global product-state minimum (multistart, periods 1-4):")
    best = global_min()
    e_mf = best["e"]
    print(f"\n  GLOBAL MF minimum e/site = {e_mf:.12f}  (period p={best['p']})")
    st = _unpack(best["x"], best["p"])
    for j, phi in enumerate(st):
        m, Q = site_moments(phi)
        print(f"    site {j}: m = [{m[0]:+.4f} {m[1]:+.4f} {m[2]:+.4f}]  |m|={np.linalg.norm(m):.4f}")

    # (3) real-space SCF confirmation (Neel + nematic + random seeds)
    print("\n[scf] real-space molecular-field SCF, L=8 PBC, seed scan:")
    scf_best = np.inf
    for seed in ["neel", "nematic", "random", "random", "random"]:
        e, _, nit = scf(8, seed=seed)
        print(f"    seed={seed:8s} -> e/site={e:.12f}  (iters={nit})")
        scf_best = min(scf_best, e)
    print(f"    SCF best e/site = {scf_best:.12f}")

    # (4) variational upper-bound gate: MF total >= exact -2L/3, via dense ED
    print("\n[gate2] variational upper bound vs exact -2L/3 (dense ED):")
    for L in (2, 4, 6, 8):
        e_ex = ed_ground_energy(L, pbc=True) / L
        ok = e_mf >= e_ex - 1e-9
        print(f"    L={L}: e_exact/site={e_ex:.10f}  e_MF/site={e_mf:.10f}  "
              f"MF>=exact? {ok}  (oracle -2/3={-2/3:.10f})")
        assert ok, "MF is NOT a valid variational upper bound!"

    # (5) benchmark headline
    rel = abs(e_mf - E_ORACLE) / abs(E_ORACLE)
    print("\n" + "=" * 70)
    print(f"MF e/site   = {e_mf:.12f}")
    print(f"oracle e/site = {E_ORACLE:.12f}")
    print(f"rel_err     = {rel:.10f}  ({100*rel:.4f}%)")
    print("=" * 70)


if __name__ == "__main__":
    main()
