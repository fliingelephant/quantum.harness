"""Sign-structure probe for the AKLT spin-1 bond in the SSE site-local basis.

Question: does there exist a single-site (product) basis U in which the AKLT
bond operator h = S.S' + (1/3)(S.S')^2 has all OFF-DIAGONAL matrix elements <= 0
(stoquastic / sign-free for SSE)?  SSE needs off-diagonal(h) <= 0 so that
(offset - h) has non-negative elements.

Also verifies the oracle convention: full chain e0/site = -2/3.
"""
import numpy as np
from numpy import kron
import itertools

# ---- spin-1 operators (Sz = +1, 0, -1 basis) ----
s = 1
Sz = np.diag([1.0, 0.0, -1.0])
Sp = np.zeros((3, 3))
# S+ |m> = sqrt(s(s+1)-m(m+1)) |m+1>; ordering [ |+1>,|0>,|-1> ]
Sp[0, 1] = np.sqrt(2)  # |0> -> |+1>
Sp[1, 2] = np.sqrt(2)  # |-1> -> |0>
Sm = Sp.T
Sx = 0.5 * (Sp + Sm)
Sy = -0.5j * (Sp - Sm)
I3 = np.eye(3)

def bond_op():
    SS = kron(Sx, Sx) + kron(Sy, Sy) + kron(Sz, Sz)
    SS = np.real(SS)
    return SS + (1.0 / 3.0) * (SS @ SS)

h = bond_op()
print("=== AKLT bond h = S.S' + (1/3)(S.S')^2  (Sz basis) ===")
print("Hermitian:", np.allclose(h, h.conj().T), " real:", np.allclose(h, h.real))

# spin-2 projector check: h should equal 2*P2 - 2/3
# total spin of two spin-1: eigen-decompose SS -> eigenvalues 1 (S=2), -1 (S=1), -2 (S=0)
SS = np.real(kron(Sx, Sx) + kron(Sy, Sy) + kron(Sz, Sz))
evals, evecs = np.linalg.eigh(SS)
# S=2 -> SS eig = 1 ; multiplicity 5
P2 = np.zeros((9, 9))
for k in range(9):
    if abs(evals[k] - 1.0) < 1e-9:
        v = evecs[:, k:k+1]
        P2 += v @ v.T
print("h == 2*P2 - 2/3 ?", np.allclose(h, 2 * P2 - (2.0/3.0) * np.eye(9)))
print("rank P2 =", int(round(np.trace(P2))), "(expect 5)")

def offdiag_report(M, label):
    A = M.copy()
    od = A - np.diag(np.diag(A))
    pos = od[od > 1e-12]
    neg = od[od < -1e-12]
    print(f"  [{label}] offdiag: #pos={pos.size} (max {od.max():.4f}), "
          f"#neg={neg.size} (min {od.min():.4f})")
    return pos.size, neg.size

print("\n=== off-diagonal signs of h in Sz basis (need ALL <= 0 for sign-free) ===")
offdiag_report(h, "Sz basis, no gauge")

# sublattice z-rotation gauge: on site 2, Sp -> -Sp (S+ sign flip). U = diag phases.
# e^{i pi Sz} on spin-1: diag(e^{i pi}, 1, e^{-i pi}) = diag(-1,1,-1)
Uz = np.diag([-1.0, 1.0, -1.0])
def apply_gauge_site2(M, U):
    G = kron(I3, U)
    return G @ M @ G.conj().T
h_gauge = apply_gauge_site2(h, Uz)
offdiag_report(h_gauge, "Sz basis + sublattice z-rotation on site2")

# Try rotations about x and y by pi on site2, and combos
def rot(axis, theta):
    if axis == 'x': G = Sx
    elif axis == 'y': G = np.real(-1j*Sy)*1j  # keep Sy
    else: G = Sz
    from scipy.linalg import expm
    return expm(-1j*theta*(Sx if axis=='x' else (Sy if axis=='y' else Sz)))

try:
    from scipy.linalg import expm
    print("\n=== scan single-site rotations on BOTH sites (same U) and sublattice (U1,U2) ===")
    best = None
    axes = ['x','y','z']
    thetas = np.linspace(0, np.pi, 13)
    # same-U on both sites
    for ax in axes:
        for th in thetas:
            U = expm(-1j*th*(Sx if ax=='x' else (Sy if ax=='y' else Sz)))
            G = kron(U,U)
            M = np.real(G @ h @ G.conj().T)
            od = M - np.diag(np.diag(M))
            maxpos = od.max()
            if best is None or maxpos < best[0]:
                best = (maxpos, f"sameU axis={ax} theta={th:.3f}")
    # sublattice: U on site1 = I, U on site2 = rotation (AFM gauge style)
    for ax in axes:
        for th in thetas:
            U = expm(-1j*th*(Sx if ax=='x' else (Sy if ax=='y' else Sz)))
            G = kron(I3,U)
            M = np.real(G @ h @ G.conj().T)
            od = M - np.diag(np.diag(M))
            maxpos = od.max()
            if best is None or maxpos < best[0]:
                best = (maxpos, f"subl axis={ax} theta={th:.3f}")
    print("  best max-offdiag over rotation scan:", best)
    print("  (need max-offdiag <= 0 for sign-free; positive => residual sign problem)")
except Exception as e:
    print("scipy scan skipped:", e)

# ---- brute numerical search for ANY sign-free single-site basis (3x3 unitary) ----
# minimize sum of positive off-diagonal elements over U (same on both sites) and (U1,U2)
def total_pos_offdiag(params, split=False):
    from scipy.linalg import expm
    # parametrize U via anti-hermitian generator (real: 3 params for SO(3) subgroup is enough by SU(2) sym,
    # but allow full u(3): 9 real params for a general 3x3 anti-herm? use 3 (rotations) + optional)
    def make_U(p):
        # general 3x3 anti-hermitian from 9 reals (3 real diag imag, 3 complex offdiag)
        A = np.zeros((3,3), dtype=complex)
        A[0,1] = p[0] + 1j*p[1]; A[0,2] = p[2] + 1j*p[3]; A[1,2] = p[4] + 1j*p[5]
        A = A - A.conj().T
        A += 1j*np.diag([p[6], p[7], p[8]])
        return expm(A)
    if split:
        U1 = make_U(params[:9]); U2 = make_U(params[9:18])
    else:
        U1 = make_U(params[:9]); U2 = U1
    G = kron(U1, U2)
    M = np.real(G @ h @ G.conj().T)
    od = M - np.diag(np.diag(M))
    return np.sum(od[od > 0])

try:
    from scipy.optimize import minimize
    print("\n=== numerical optimization: minimize sum of positive off-diagonal ===")
    for split in [False, True]:
        n = 18 if split else 9
        best_f = np.inf
        for trial in range(30):
            x0 = np.random.randn(n) * 0.8
            r = minimize(lambda p: total_pos_offdiag(p, split=split), x0,
                         method='Nelder-Mead',
                         options={'maxiter': 4000, 'xatol':1e-8, 'fatol':1e-10})
            if r.fun < best_f:
                best_f = r.fun
        tag = "sublattice (U1,U2 independent)" if split else "uniform (U same)"
        print(f"  [{tag}] min sum(positive offdiag) = {best_f:.6e}")
        print("    -> sign-free iff this is ~0")
except Exception as e:
    print("optimization skipped:", e)

# ---- cross-check: full chain e0/site for small L (oracle convention) ----
def build_chain(L, pbc=True):
    dim = 3**L
    H = np.zeros((dim, dim))
    ops = [Sx, Sy, Sz]
    def site_op(op, i):
        mats = [I3]*L
        mats[i] = op
        out = mats[0]
        for m in mats[1:]:
            out = kron(out, m)
        return out
    # build S.S' + 1/3 (S.S')^2 per bond
    bonds = [(i, i+1) for i in range(L-1)]
    if pbc: bonds.append((L-1, 0))
    for (i, j) in bonds:
        SS = np.zeros((dim,dim), dtype=complex)
        for op in ops:
            SS = SS + site_op(op, i) @ site_op(op, j)
        SS = np.real(SS)
        H += SS + (1.0/3.0) * (SS @ SS)
    return H

for L in [6, 8]:
    H = build_chain(L, pbc=True)
    e0 = np.linalg.eigvalsh(H)[0]
    print(f"\nL={L} PBC: E0={e0:.10f}  e0/site={e0/L:.10f}  (oracle -2/3={-2/3:.10f})")
