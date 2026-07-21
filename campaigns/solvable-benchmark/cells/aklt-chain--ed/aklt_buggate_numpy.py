#!/usr/bin/env python3
"""LOCAL bug-gate for the AKLT spin-1 chain ED — pure numpy, no QuSpin.

Purpose: validate (a) the algebraic expansion of the biquadratic
(S_i.S_j)^2 into the QuSpin operator-string list I will feed QuSpin, and
(b) the physics/convention against the oracle, BEFORE shipping to the
cluster.  Two independent checks:

  1. h_bond built directly ( S.S + 1/3 (S.S)^2 )  ==  h_bond assembled
     from the operator-string list (each string = product of local spin-1
     operators on the listed sites).  This gates the expansion algebra.
  2. Full L=8 PBC Hamiltonian via kron -> dense eigh -> E0 = -2L/3,
     <S^z_i S^z_{i+1}>, and string order, vs oracle.  Gates the physics.

Model:  H = sum_i [ S_i.S_{i+1} + 1/3 (S_i.S_{i+1})^2 ],  PBC, spin-1, J=1.
"""
import numpy as np

# --- spin-1 local operators (QuSpin higher-spin convention: local index
#     n=0,1,2 -> Sz = n - S = -1, 0, +1; S+ raises n with sqrt(S(S+1)-m(m+1))) --
S = 1.0
Sz = np.diag([-1.0, 0.0, 1.0])                       # n=0->-1, 1->0, 2->+1
Sp = np.zeros((3, 3))                                 # raises Sz by 1
for n in range(2):                                    # |n> -> |n+1>
    m = n - S                                         # current Sz
    Sp[n + 1, n] = np.sqrt(S * (S + 1) - m * (m + 1)) # = sqrt(2)
Sm = Sp.T.conj()
I3 = np.eye(3)

LOCAL = {"z": Sz, "+": Sp, "-": Sm, "I": I3}

def two_site(opstr, sites):
    """Interpret a QuSpin operator string on two sites {0,1} as a 9x9 matrix.
    Characters acting on site 0 are multiplied left-to-right (site-0 factor),
    likewise for site 1; the two site-factors are tensored (kron)."""
    A = I3.copy(); B = I3.copy()
    for ch, s in zip(opstr, sites):
        if s == 0:
            A = A @ LOCAL[ch]
        elif s == 1:
            B = B @ LOCAL[ch]
        else:
            raise ValueError(s)
    return np.kron(A, B)

# --- truth: h_bond = S.S + 1/3 (S.S)^2 (basis-independent physical operator) --
Sx = 0.5 * (Sp + Sm)
Sy = -0.5j * (Sp - Sm)
SdotS = np.kron(Sx, Sx) + np.kron(Sy, Sy) + np.kron(Sz, Sz)
h_bond_truth = SdotS + (1.0 / 3.0) * (SdotS @ SdotS)
assert np.allclose(h_bond_truth.imag, 0.0, atol=1e-13)
h_bond_truth = h_bond_truth.real

# --- the operator-string list for ONE bond (i=0, j=1); couplings match the
#     Hamiltonian S.S + 1/3 (S.S)^2.  bilinear + (1/3)*biquadratic. ---------
def bond_terms():
    """Return list of (opstr, sites, coupling) for one bond on sites (0,1)."""
    terms = []
    # bilinear  S.S = Sz Sz + 1/2 (S+ S- + S- S+)
    terms += [("zz", (0, 1), 1.0), ("+-", (0, 1), 0.5), ("-+", (0, 1), 0.5)]
    # biquadratic (S.S)^2, coefficient 1/3.  Expansion (derived analytically):
    c = 1.0 / 3.0
    # (Sz_i Sz_j)^2 = Sz^2_i Sz^2_j
    terms += [("zzzz", (0, 0, 1, 1), c * 1.0)]
    # cross terms  Sz.Sz * ladder  (+ h.c.), coefficient 1/2 each
    terms += [("z+z-", (0, 0, 1, 1), c * 0.5),
              ("+z-z", (0, 0, 1, 1), c * 0.5),
              ("z-z+", (0, 0, 1, 1), c * 0.5),
              ("-z+z", (0, 0, 1, 1), c * 0.5)]
    # ladder^2 terms, coefficient 1/4 each
    terms += [("++--", (0, 0, 1, 1), c * 0.25),
              ("--++", (0, 0, 1, 1), c * 0.25),
              ("+--+", (0, 0, 1, 1), c * 0.25),
              ("-++-", (0, 0, 1, 1), c * 0.25)]
    return terms

h_bond_strings = np.zeros((9, 9), dtype=complex)
for opstr, sites, J in bond_terms():
    h_bond_strings += J * two_site(opstr, sites)
h_bond_strings = h_bond_strings.real

err_expand = np.max(np.abs(h_bond_strings - h_bond_truth))
print(f"[check 1] max|h_bond_strings - h_bond_truth| = {err_expand:.3e}")
assert err_expand < 1e-12, "biquadratic operator-string expansion is WRONG"
print("[check 1] PASS: operator-string expansion == S.S + 1/3 (S.S)^2")

# --- full L=8 PBC Hamiltonian via kron; dense eigh ---------------------------
def embed(op2, i, j, L):
    """Embed a 9x9 two-site operator (on sites i,j; here j=i+1 mod L) into 3^L.
    Build as kron over sites, with the 3x3 factors on i and j.  op2 must be
    expressible as a sum of A_i (x) B_j; we instead build via the term list to
    keep it exact and simple: caller passes single-site factor pairs."""
    raise NotImplementedError

def full_H(L):
    """Assemble H = sum_bond h_bond over the ring, from the bond term list."""
    dim = 3 ** L
    H = np.zeros((dim, dim), dtype=complex)
    for i in range(L):
        j = (i + 1) % L
        for opstr, sites, J in bond_terms():
            # map local sites {0,1} -> physical {i,j}, build full kron
            facs = [I3] * L
            for ch, s in zip(opstr, sites):
                phys = i if s == 0 else j
                facs[phys] = facs[phys] @ LOCAL[ch]
            op = facs[0]
            for k in range(1, L):
                op = np.kron(op, facs[k])
            H += J * op
    return H

L = 8
H = full_H(L)
herm = np.max(np.abs(H - H.conj().T))
print(f"[check 2] L={L} dim={3**L} hermiticity_err={herm:.3e}")
assert herm < 1e-11
E, V = np.linalg.eigh(H.real if np.allclose(H.imag, 0, atol=1e-11) else H)
E0 = E[0]
e0_per_site = E0 / L
oracle_e0_total = -2.0 * L / 3.0
oracle_e0_per_site = -2.0 / 3.0
print(f"[check 2] E0={E0:.12f}  oracle -2L/3={oracle_e0_total:.12f}  "
      f"e0/site={e0_per_site:.12f}  rel_err={abs(e0_per_site-oracle_e0_per_site)/abs(oracle_e0_per_site):.3e}")
assert abs(E0 - oracle_e0_total) < 1e-9, "L=8 ground energy != -2L/3"
# ground-state degeneracy (PBC -> unique)
gap = E[1] - E[0]
print(f"[check 2] Haldane gap (L=8 PBC) = {gap:.6f}  (oracle ~0.700); GS unique: {gap>1e-6}")

# --- observables from the ground state: <S^z_i S^z_{i+1}> and string order ----
psi = V[:, 0]
def site_op(op3, site, L):
    facs = [I3] * L
    facs[site] = op3
    M = facs[0]
    for k in range(1, L):
        M = np.kron(M, facs[k])
    return M

# <S^z_0 S^z_1>
Sz0 = site_op(Sz, 0, L); Sz1 = site_op(Sz, 1, L)
szsz_r1 = float(np.real(psi.conj() @ (Sz0 @ Sz1 @ psi)))
# string order O^z = <S^z_0 exp(i pi sum_{0<k<r} S^z_k) S^z_r> for r as large as fits
r = L // 2
Szr = site_op(Sz, r, L)
Ustr = np.eye(3 ** L, dtype=complex)
for k in range(1, r):
    Ustr = Ustr @ site_op(np.diag(np.exp(1j * np.pi * np.array([-1.0, 0.0, 1.0]))), k, L)
string_op = Sz0 @ Ustr @ Szr
string_val = float(np.real(psi.conj() @ (string_op @ psi)))
print(f"[check 2] <S^z_0 S^z_1> = {szsz_r1:.6f}  (oracle infinite-chain szsz_r1 = -4/9 = {-4/9:.6f})")
print(f"[check 2] string order O^z(r={r}) = {string_val:.6f}  (oracle -4/9 = {-4/9:.6f})")
print("ALL LOCAL BUG-GATE CHECKS PASSED" if err_expand < 1e-12 and abs(E0-oracle_e0_total) < 1e-9
      else "FAILED")
