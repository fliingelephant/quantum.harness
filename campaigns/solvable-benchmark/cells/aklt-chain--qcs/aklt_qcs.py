"""AKLT spin-1 chain via quantum-circuit simulation (TensorCircuit-NG).

Method cell: aklt-chain x qcs (solvable-benchmark campaign).

Physics.  The AKLT ground state H = sum_bond [ S_i.S_j + 1/3 (S_i.S_j)^2 ] is the
*exact* bond-dimension-2 valence-bond-solid MPS, so the accuracy of any faithful
representation is machine-limited at every L; the qcs frontier is a *computational*
wall (circuit-simulator cost), not an accuracy wall.  We measure "what qcs achieves"
by encoding each spin-1 site into 2 qubits and simulating the exact AKLT preparation
with TensorCircuit-NG.

Encoding (Schwinger / symmetric-triplet, 2 qubits per site, qubit |0> = spin-up):
    |m=+1> = |00> ,  |m=0> = (|01>+|10>)/sqrt(2) ,  |m=-1> = |11>
    (the antisymmetric singlet (|01>-|10>)/sqrt(2) is the unused 4th state)
Under this encoding the encoded spin operators are pure Pauli sums:
    S^z_site      = (Z_a + Z_b)/2
    e^{i pi S^z}  = -Z_a Z_b            (used by the string order parameter)
so energies, S^zS^z correlators, and string order are all Pauli observables.

Qutrit ordering matches the oracle: index 0,1,2  <->  S^z = +1, 0, -1.
"""
from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------- spin-1 ops
_S2 = np.sqrt(2.0)
SP = np.array([[0, _S2, 0], [0, 0, _S2], [0, 0, 0]], complex)   # S^+  (d=3, Sz=+1,0,-1)
SM = SP.conj().T
SX = 0.5 * (SP + SM)
SY = 0.5j * (SM - SP)
SZ = np.diag([1.0, 0.0, -1.0]).astype(complex)

# exact AKLT MPS matrices (physical index +1, 0, -1), from ORACLE.md
A_PLUS = np.sqrt(2.0 / 3.0) * np.array([[0, 1], [0, 0]], complex)
A_ZERO = -np.sqrt(1.0 / 3.0) * np.array([[1, 0], [0, -1]], complex)
A_MINUS = -np.sqrt(2.0 / 3.0) * np.array([[0, 0], [1, 0]], complex)
A_MATS = [A_PLUS, A_ZERO, A_MINUS]

# ------------------------------------------------------- qutrit -> 2 qubits
# W: 4x3 isometry, columns = encoded |+1>,|0>,|-1> in the 2-qubit basis
# 2-qubit basis index = 2*q_a + q_b : |00>=0, |01>=1, |10>=2, |11>=3
W = np.zeros((4, 3), complex)
W[0b00, 0] = 1.0                       # |+1> = |00>
W[0b01, 1] = 1.0 / _S2                 # |0>  = (|01>+|10>)/sqrt2
W[0b10, 1] = 1.0 / _S2
W[0b11, 2] = 1.0                       # |-1> = |11>


def bond_operator_qubit():
    """16x16 encoded bond term M = (W kron W) h (W kron W)^dagger on 4 qubits
    (a_i, b_i, a_j, b_j), where h = S.S + 1/3 (S.S)^2 on qutrit_i kron qutrit_j."""
    SS = np.kron(SX, SX) + np.kron(SY, SY) + np.kron(SZ, SZ)   # 9x9
    h = SS + (1.0 / 3.0) * (SS @ SS)
    WW = np.kron(W, W)                                          # 16x9
    return WW @ h @ WW.conj().T                                 # 16x16, Hermitian


# ---- Pauli-string form of the bond term (for MPSCircuit.expectation_ps) ----
_PAULI = {"I": np.eye(2, dtype=complex),
          "X": np.array([[0, 1], [1, 0]], complex),
          "Y": np.array([[0, -1j], [1j, 0]], complex),
          "Z": np.array([[1, 0], [0, -1]], complex)}


def _spin1_qubit(alpha):
    """Encoded spin-1 operator S^alpha = (sigma^alpha_a + sigma^alpha_b)/2 on 2 qubits."""
    P = _PAULI[alpha]
    return 0.5 * (np.kron(P, np.eye(2)) + np.kron(np.eye(2), P))


def bond_pauli_terms(tol=1e-12):
    """Decompose the 4-qubit bond term (a_i,b_i,a_j,b_j) into Pauli strings.

    Uses S^alpha = (sigma_a+sigma_b)/2 directly (exact spin-1 op on the triplet),
    so M = S_i.S_j + 1/3 (S_i.S_j)^2 is a 16x16 Hermitian operator; return the list
    of (real coeff, 4-char pauli string) with |coeff|>tol."""
    Sx = _spin1_qubit("X"); Sy = _spin1_qubit("Y"); Sz = _spin1_qubit("Z")
    SS = np.kron(Sx, Sx) + np.kron(Sy, Sy) + np.kron(Sz, Sz)   # 16x16
    M = SS + (1.0 / 3.0) * (SS @ SS)
    labels = "IXYZ"
    terms = []
    for idx in range(256):
        s = ""
        digs = [(idx >> (2 * q)) & 3 for q in range(4)]        # q0..q3
        P = 1.0
        for q in range(4):
            s += labels[digs[q]]
        Pmat = _PAULI[s[0]]
        for ch in s[1:]:
            Pmat = np.kron(Pmat, _PAULI[ch])
        coeff = np.trace(Pmat @ M) / 16.0
        if abs(coeff) > tol:
            assert abs(coeff.imag) < 1e-12, (s, coeff)
            terms.append((coeff.real, s))
    return terms


def aklt_mps_state_qutrit(L, pbc=True):
    """Exact AKLT state vector in the 3^L qutrit space.
    PBC: psi(m) = Tr(prod A^m).  OBC: psi(m) = <bL| prod A^m |bR> with the
    canonical boundary that removes the edge spin-1/2 degeneracy (bL=bR=|0>)."""
    dim = 3 ** L
    psi = np.zeros(dim, complex)
    bL = np.array([1.0, 0.0], complex)
    bR = np.array([1.0, 0.0], complex)
    for idx in range(dim):
        ms, t = [], idx
        for _ in range(L):
            ms.append(t % 3)
            t //= 3
        M = np.eye(2, dtype=complex)
        for m in reversed(ms):          # site 0 most significant (kron order)
            M = M @ A_MATS[m]
        psi[idx] = np.trace(M) if pbc else bL @ M @ bR
    nrm = np.linalg.norm(psi)
    return psi / nrm


def embed_qutrit_to_qubit(psi_qutrit, L):
    """Map a 3^L qutrit state vector into the 2^{2L} qubit space via W per site.
    Qubit ordering per site i: (a_i, b_i) = (qubit 2i, qubit 2i+1)."""
    T = psi_qutrit.reshape([3] * L)        # axes m_0 .. m_{L-1}
    Wt = W.reshape(2, 2, 3)                 # [a, b, m]
    for k in range(L):
        # axes 0..2k-1 = converted qubits; axis 2k = m_k; contract it out
        T = np.tensordot(T, Wt, axes=([2 * k], [2]))       # appends new [a,b] at the end
        T = np.moveaxis(T, [T.ndim - 2, T.ndim - 1], [2 * k, 2 * k + 1])
    return T.reshape(2 ** (2 * L))


def aklt_qubit_mps(L, pbc=False):
    """Build the exact AKLT state as a qubit MPS: a list of 2L rank-3 tensors
    (left_bond, phys=2, right_bond) in the MPSCircuit convention, OBC boundaries=1.

    Each spin-1 site tensor A[chiL, m, chiR] (chi=2) is mapped to 2 qubits by W and
    SVD-split into (chiL, a, k)(k, b, chiR).  OBC uses boundary vector [1,0] on both
    ends (the canonical edge choice); pbc=True approximates the ring by closing the
    boundary bond, valid up to O(3^-L) and only used for small cross-checks."""
    Wt = W.reshape(2, 2, 3)                 # [a, b, m]
    bvec = np.array([1.0, 0.0], complex)
    tensors = []
    for i in range(L):
        # qutrit site tensor T[chiL, m, chiR], chi = 2
        T = np.stack([A_MATS[m] for m in range(3)], axis=1)   # (2, 3, 2): [chiL, m, chiR]
        if not pbc:
            if i == 0:
                T = np.tensordot(bvec, T, axes=([0], [0]))[None, :, :]   # (1, 3, 2)
            if i == L - 1:
                T = np.tensordot(T, bvec, axes=([2], [0]))[:, :, None]   # (chiL, 3, 1)
        chiL, _, chiR = T.shape
        # apply W: G[chiL, a, b, chiR]
        G = np.tensordot(T, Wt, axes=([1], [2]))              # (chiL, chiR, a, b)
        G = np.transpose(G, (0, 2, 3, 1))                     # (chiL, a, b, chiR)
        mat = G.reshape(chiL * 2, 2 * chiR)
        U, s, Vh = np.linalg.svd(mat, full_matrices=False)
        k = np.sum(s > 1e-12)
        U, s, Vh = U[:, :k], s[:k], Vh[:k, :]
        Ba = U.reshape(chiL, 2, k)                            # (chiL, a, k)
        Bb = (np.diag(s) @ Vh).reshape(k, 2, chiR)            # (k, b, chiR)
        tensors.append(Ba)
        tensors.append(Bb)
    return tensors
