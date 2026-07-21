"""Prototype: Weiss mean-field SFF for the self-dual kicked Ising Floquet model.

Weiss decoupling of the Ising coupling J sz_j sz_{j+1}:
   sz_j sz_{j+1} -> m_j sz_{j+1} + sz_j m_{j+1} - m_j m_{j+1},   m_j = <sz_j>.
The SFF is an INFINITE-TEMPERATURE trace K(t)=<|tr U_F^t|^2>_h, so the
self-consistent Weiss field is m_j = tr(sz_j)/tr(I) = 0. The decoupled Floquet
operator is therefore a PRODUCT over sites:
   U_F^mf = (X)_j u_j,   u_j = e^{-i b sx} e^{-i h_j sz},   b = pi/4.
Each u_j in SU(2): tr(u_j^t) = 2 cos(alpha_j t), cos alpha_j = cos(b) cos(h_j).
=> tr(U_F^mf)^t = prod_j 2 cos(alpha_j t)  (REAL),
   K^mf(t) = < prod_j 4 cos^2(alpha_j t) >_h = g(t)^L  (h_j i.i.d.),
   g(t) = < 4 cos^2(alpha t) >_h.
"""
import numpy as np
from scipy.linalg import expm

I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], complex)
Z = np.array([[1, 0], [0, -1]], complex)
b = np.pi / 4


def op_at(op, site, L):
    mats = [I2] * L
    mats[site] = op
    out = mats[0]
    for m in mats[1:]:
        out = np.kron(out, m)
    return out


def uf_mf_bruteforce(L, h):
    """U_F^mf = prod_j u_j built as a full 2^L operator (m=0 decoupling)."""
    d = 2 ** L
    U = np.eye(d, dtype=complex)
    kick = expm(-1j * b * X)
    for s in range(L):
        U = op_at(expm(-1j * h[s] * Z), s, L) @ U
    for s in range(L):
        U = op_at(kick, s, L) @ U
    return U


def sff_mf_bruteforce(L, nreal, tmax, seed):
    """Direct: build 2^L operator, tr(U^t) via eigenphases, average |.|^2."""
    rng = np.random.default_rng(seed)
    K = np.zeros(tmax + 1)
    per = np.zeros((nreal, tmax + 1))
    for r in range(nreal):
        h = rng.uniform(-np.pi, np.pi, L)
        U = uf_mf_bruteforce(L, h)
        E = np.linalg.eigvals(U)
        p = np.ones_like(E)
        for t in range(1, tmax + 1):
            p = p * E
            per[r, t] = abs(p.sum()) ** 2
    return per.mean(0)


def g_of_t_quad(t, npts=200001):
    """g(t) = <4 cos^2(alpha t)>_h, cos alpha = cos(b) cos(h), h~U(-pi,pi)."""
    h = np.linspace(-np.pi, np.pi, npts)
    ca = np.cos(b) * np.cos(h)
    ca = np.clip(ca, -1, 1)
    alpha = np.arccos(ca)
    integ = 4 * np.cos(alpha * t) ** 2
    return np.trapz(integ, h) / (2 * np.pi) if hasattr(np, "trapz") else np.trapezoid(integ, h) / (2 * np.pi)


def sff_mf_product(L, nreal, tmax, seed):
    """Direct product-form MC: K^mf(t)= <prod_j 4cos^2(alpha_j t)> (no 2^L build)."""
    rng = np.random.default_rng(seed)
    per = np.zeros((nreal, tmax + 1))
    for r in range(nreal):
        h = rng.uniform(-np.pi, np.pi, L)
        ca = np.clip(np.cos(b) * np.cos(h), -1, 1)
        alpha = np.arccos(ca)
        for t in range(1, tmax + 1):
            per[r, t] = np.prod(4 * np.cos(alpha * t) ** 2)
    return per.mean(0)


if __name__ == "__main__":
    tmax = 5
    # 1) analytic g(t) and K^mf = g^L at L=8,10
    print("=== g(t) via quadrature, and K^mf(t)=g(t)^L ===")
    gs = {t: g_of_t_quad(t) for t in range(1, tmax + 1)}
    for t in range(1, tmax + 1):
        print(f"  g({t}) = {gs[t]:.6f}   g^8 = {gs[t]**8:.4g}   g^10 = {gs[t]**10:.4g}   (exact SFF ~ {2*t-1 if t<=5 else 2*t})")

    # 2) brute-force 2^L operator trace vs analytic (bug gate), L=8
    print("\n=== brute-force 2^L operator SFF (L=8, 400 real, seed 7) vs g^8 ===")
    K_bf = sff_mf_bruteforce(8, 400, tmax, 7)
    for t in range(1, tmax + 1):
        print(f"  t={t}: bruteforce={K_bf[t]:.4g}   g^8={gs[t]**8:.4g}   ratio={K_bf[t]/gs[t]**8:.4f}")

    # 3) product-form MC vs analytic (L=8)
    print("\n=== product-form MC (L=8, 400 real, seed 7) vs g^8 ===")
    K_pr = sff_mf_product(8, 400, tmax, 7)
    for t in range(1, tmax + 1):
        print(f"  t={t}: product={K_pr[t]:.4g}   g^8={gs[t]**8:.4g}")
