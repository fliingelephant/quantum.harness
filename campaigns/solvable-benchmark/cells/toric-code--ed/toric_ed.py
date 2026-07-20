#!/usr/bin/env python3
"""Exact diagonalization of the toric code on an L x L square torus.

Model (matches .knowledge/solvable/toric-code/ORACLE.md exactly):

    H = - sum_v A_v - sum_p B_p ,   A_v = prod_{e in star(v)} sigma^x_e ,
                                    B_p = prod_{e in plaq(p)} sigma^z_e

Spin-1/2 qubits on the 2 L^2 edges of the torus; J = 1. All A_v, B_p commute
(commuting-projector stabilizer Hamiltonian). Exact benchmarks (any L):
    gsd (ground-state degeneracy) = 4 ,  gap_pair = 4 ,  E0 = -2 L^2 (E0/qubit = -1).

METHOD -- exact diagonalization, two routes:

  * fullspace : build H = -sum A_v - sum B_p as a sparse 2^(2L^2) matrix (kron of
    Paulis) and take the lowest eigenpairs with Lanczos/dense. Only small L; this
    is the bug-gate that proves the flux-free route keeps the true low-energy
    spectrum. No symmetry exploited.

  * fluxfree  : the size lever. Every plaquette operator B_p is DIAGONAL in the
    sigma^z basis, so it is a conserved Z2 charge. Fixing all B_p = +1 selects the
    flux-free sector -- the GF(2) null space of the L^2 x n plaquette parity-check
    matrix, of dimension L^2 + 1 (rank L^2 - 1, one dependency prod_p B_p = 1).
    Parameterise that sector by its L^2+1 FREE coordinates (the non-pivot edges);
    the basis index IS the packed free-bit integer c in [0, 2^(L^2+1)). Because each
    star vector a_v lies in the code, the star acts as a pure XOR-by-constant on the
    index:  A_v : c -> c XOR f_v  with  f_v = free-coord projection of a_v.
    So M := -sum_v A_v is matrix-free (no state array, no lookups): (M psi)[c] =
    -sum_v psi[c XOR f_v]. In the flux-free sector H = M - L^2 I, so the toric-code
    energies are eig(M) - L^2. Effective dimension collapses 2^(2L^2) -> 2^(L^2+1)
    (L=5: 2^50 -> 2^26). This is the method-ed "custom build" route: neither XDiag
    nor QuSpin natively expresses local Z2 stabilizer sectors.

The A_v are NOT fixed -- they are diagonalised numerically by Lanczos; gsd and the
gap emerge from the returned spectrum, so this is honest symmetry-sector ED, not the
analytic stabilizer count.
"""
import argparse
import json
import sys
import time

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import LinearOperator, eigsh

# ----------------------------------------------------------------------------
# Geometry -- identical indexing to .knowledge/solvable/toric-code/oracle.py
# ----------------------------------------------------------------------------


def edge_index(x, y, d, L):
    """Edge = (site (x,y), direction d): d=0 horizontal (+x), d=1 vertical (+y)."""
    return 2 * ((y % L) * L + (x % L)) + d


def star_edges(x, y, L):
    """Four edges meeting at vertex (x,y): E/W horizontals, N/S verticals."""
    return [edge_index(x, y, 0, L),
            edge_index(x - 1, y, 0, L),
            edge_index(x, y, 1, L),
            edge_index(x, y - 1, 1, L)]


def plaquette_edges(x, y, L):
    """Four edges around the face whose SW corner is vertex (x,y)."""
    return [edge_index(x, y, 0, L),
            edge_index(x, y + 1, 0, L),
            edge_index(x, y, 1, L),
            edge_index(x + 1, y, 1, L)]


def star_masks(L):
    """Integer bitmask (over n=2L^2 edges) of each star's 4 edges."""
    masks = []
    for y in range(L):
        for x in range(L):
            m = 0
            for e in star_edges(x, y, L):
                m ^= 1 << e
            masks.append(m)
    return masks


def plaquette_bitrows(L):
    """Each plaquette as an n-bit parity row (1 where sigma^z sits)."""
    n = 2 * L * L
    rows = []
    for y in range(L):
        for x in range(L):
            r = np.zeros(n, dtype=np.uint8)
            for e in plaquette_edges(x, y, L):
                r[e] ^= 1
            rows.append(r)
    return np.array(rows, dtype=np.uint8), n


# ----------------------------------------------------------------------------
# GF(2) reduced row echelon -> pivot / free columns of the parity-check matrix
# ----------------------------------------------------------------------------


def gf2_rref(M):
    """Return (R, pivots) with R in RREF over GF(2) and pivots the pivot columns."""
    R = (np.array(M, dtype=np.uint8) % 2).copy()
    rows, cols = R.shape
    pivots = []
    r = 0
    for c in range(cols):
        piv = next((i for i in range(r, rows) if R[i, c]), None)
        if piv is None:
            continue
        R[[r, piv]] = R[[piv, r]]
        mask = (R[:, c] == 1)
        mask[r] = False
        R[mask] ^= R[r]
        pivots.append(c)
        r += 1
        if r == rows:
            break
    return R, pivots


# ----------------------------------------------------------------------------
# Flux-free route -- free-coordinate matrix-free Lanczos
# ----------------------------------------------------------------------------


def fluxfree_setup(L):
    """Return (free_cols, f_masks, dim_log2) for the all-B_p=+1 sector.

    free_cols : the L^2+1 non-pivot edges parameterising the sector.
    f_masks   : per-star XOR constant f_v over the packed free coordinates.
    """
    P, n = plaquette_bitrows(L)
    _, pivots = gf2_rref(P)
    pivot_set = set(pivots)
    free_cols = [c for c in range(n) if c not in pivot_set]
    assert len(free_cols) == L * L + 1, (len(free_cols), L * L + 1)

    # bit j of a free-coordinate index <-> edge free_cols[j]
    f_masks = []
    for a in star_masks(L):
        f = 0
        for j, e in enumerate(free_cols):
            if (a >> e) & 1:
                f |= 1 << j
        f_masks.append(f)
    return free_cols, np.array(f_masks, dtype=np.uint64), len(free_cols)


def fluxfree_matvec_operator(L, dtype=np.float64):
    """LinearOperator for M = -sum_v A_v on the flux-free sector (index = free bits).

    Handles single vectors (D,) and blocks (D, m): a block row-gather moves the
    same cache lines as one vector, so block solvers advance m vectors per pass.
    """
    _, f_masks, k = fluxfree_setup(L)
    D = 1 << k
    idx = np.arange(D, dtype=np.uint64)          # reused base index vector
    fmask_list = [np.uint64(f) for f in f_masks]

    def mv(psi):
        psi = np.asarray(psi, dtype=dtype)
        if psi.ndim == 1:
            out = np.zeros(D, dtype=dtype)
            for f in fmask_list:
                out -= psi[idx ^ f]              # A_v : c -> c XOR f  (contrib -1)
            return out
        out = np.zeros_like(psi)                 # block (D, m): row gather
        for f in fmask_list:
            out -= psi[idx ^ f, :]
        return out

    return LinearOperator((D, D), matvec=mv, matmat=mv, dtype=dtype), D, len(f_masks)


def solve_fluxfree(L, k=8, progress_every=10, solver="auto"):
    """Lowest-k eigenpairs of M on the flux-free sector; report toric-code energies.

    solver: "auto" | "eigsh" | "lobpcg". auto picks dense for tiny blocks, ARPACK
    eigsh while its LP64 Lanczos basis D*ncv stays safely below 2^31 int32
    elements, and LOBPCG beyond. Rationale: scipy's ARPACK is LP64 (32-bit
    Fortran ints); at D=2^26, ncv=40 the basis has 2.68e9 elements and the
    column offset overflows int32 at Lanczos vector 32 -> SIGSEGV (observed:
    slurm job 10017836, crash after ~30 matvecs, MaxRSS 21.4 GiB = ncv*D*8).
    LOBPCG (block-Krylov, pure NumPy 64-bit indexing) is the same-route remedy;
    block size k >= 2x the 4-fold degeneracy resolves the cluster natively.
    """
    t0 = time.time()
    op, D, nstar = fluxfree_matvec_operator(L)
    kfree = D.bit_length() - 1
    mem_gb = D * 8 / 2**30
    print(f"[L={L}] flux-free sector: dim = 2^{kfree} = {D}  "
          f"({nstar} stars, vector {mem_gb:.3f} GB)", flush=True)

    # self-consistency: M must be symmetric  <u|M|v> == <v|M|u>
    rng = np.random.default_rng(0)
    u = rng.standard_normal(min(D, D)).astype(np.float64)
    v = rng.standard_normal(D).astype(np.float64)
    if D <= (1 << 24):
        herm = abs(float(u @ op.matvec(v)) - float(v @ op.matvec(u)))
        print(f"[L={L}] symmetry check |<u|M|v>-<v|M|u>| = {herm:.2e}", flush=True)

    # ncv floor 40: a 4-fold degenerate ground state is under-resolved by a
    # small Krylov basis (ncv=20 silently returns gsd=3); ncv>=40 is stable.
    ncv = min(D - 1, max(4 * k + 8, 40))
    if solver == "auto":
        if D <= 2048:
            solver = "dense"
        elif D * ncv < 1_500_000_000:            # LP64 ARPACK int32 wall w/ margin
            solver = "eigsh"
        else:
            solver = "lobpcg"
    elif D <= 2048:
        solver = "dense"
    extra = {}

    if solver == "dense":                        # dense for tiny sectors
        Mdense = np.zeros((D, D))
        e = np.eye(D)
        for c in range(D):
            Mdense[:, c] = op.matvec(e[:, c])
        ev = np.sort(np.linalg.eigvalsh(Mdense))[:k]
    elif solver == "eigsh":
        it = {"n": 0, "t": time.time()}

        def cb(_):
            it["n"] += 1
            if it["n"] % progress_every == 0:
                print(f"[L={L}] Lanczos matvec ~{it['n']} "
                      f"(+{time.time()-it['t']:.1f}s)", flush=True)
                it["t"] = time.time()

        # wrap matvec to count iterations
        base_mv = op.matvec
        counted = LinearOperator(
            op.shape, matvec=lambda p: (cb(None), base_mv(p))[1], dtype=op.dtype)
        ev = np.sort(eigsh(counted, k=k, which="SA", ncv=ncv,
                           maxiter=5000, tol=0, return_eigenvectors=False))
    else:                                        # lobpcg
        from scipy.sparse.linalg import lobpcg
        rng2 = np.random.default_rng(7)
        X = np.linalg.qr(rng2.standard_normal((D, k)))[0]
        target = 1e-10 * nstar                   # |lam_hat - lam| <= ||r|| < 2.5e-9
        vals = None
        chunks = 0
        for chunk in range(60):                  # <= 3000 iterations total
            chunks = chunk + 1
            vals, X = lobpcg(op, X, largest=False, tol=1e-12, maxiter=50)
            MX = op @ X
            resid = np.linalg.norm(MX - X * vals[None, :], axis=0)
            maxres = float(resid.max())
            print(f"[L={L}] LOBPCG chunk {chunks} (<=50 iters each): "
                  f"evals={np.round(np.sort(vals) - L*L, 6)} "
                  f"max_residual={maxres:.2e} (+{time.time()-t0:.0f}s)", flush=True)
            if maxres < target:
                break
        order = np.argsort(vals)
        ev = np.array(vals)[order]
        extra = {"max_residual": maxres, "residuals": [float(r) for r in resid[order]],
                 "lobpcg_chunks_of_50": chunks,
                 "eigvalue_error_bound": maxres}  # symmetric: |lam_hat-lam|<=||r||

    energies = ev - L * L                        # H = M - L^2 I in this sector
    e0 = float(energies[0])
    gsd = int(np.sum(energies - e0 < 1e-9))
    above = energies[energies - e0 > 1e-9]
    gap = float(above[0] - e0) if len(above) else 0.0
    wall = time.time() - t0
    return {
        "L": L, "n_qubits": 2 * L * L, "route": "fluxfree", "solver": solver,
        "sector_dim": int(D), "sector_dim_log2": int(kfree),
        "e0": e0, "e0_per_qubit": e0 / (2 * L * L),
        "gsd": gsd, "gap_pair": gap,
        "lowest_energies": [float(x) for x in energies],
        "wall_s": wall, **extra,
    }


# ----------------------------------------------------------------------------
# Full-space route -- sparse H by kron (small L bug-gate, no symmetry)
# ----------------------------------------------------------------------------

_PX = sp.csr_matrix(np.array([[0, 1], [1, 0]], float))
_PZ = sp.csr_matrix(np.array([[1, 0], [0, -1]], float))
_ID2 = sp.identity(2, dtype=float, format="csr")


def _string(op, edges, n):
    mats = [_ID2] * n
    for e in edges:
        mats[e] = op
    out = mats[0]
    for m in mats[1:]:
        out = sp.kron(out, m, format="csr")
    return out


def solve_fullspace(L, k=8):
    """Lowest-k eigenpairs of the full 2^(2L^2) H (kron build). Small L only."""
    t0 = time.time()
    n = 2 * L * L
    D = 1 << n
    print(f"[L={L}] full space: dim = 2^{n} = {D}", flush=True)
    H = None
    for y in range(L):
        for x in range(L):
            A = _string(_PX, star_edges(x, y, L), n)
            B = _string(_PZ, plaquette_edges(x, y, L), n)
            H = (-A - B) if H is None else (H - A - B)
    H = H.tocsr()
    herm = abs(H - H.T).max() if H.nnz else 0.0
    if D <= 4096:
        ev = np.sort(np.linalg.eigvalsh(H.toarray()))[:k]
    else:
        ev = np.sort(eigsh(H, k=k, which="SA", return_eigenvectors=False))
    e0 = float(ev[0])
    gsd = int(np.sum(ev - e0 < 1e-9))
    above = ev[ev - e0 > 1e-9]
    gap = float(above[0] - e0) if len(above) else 0.0
    return {
        "L": L, "n_qubits": n, "route": "fullspace", "sector_dim": int(D),
        "hermiticity_error": float(herm),
        "e0": e0, "e0_per_qubit": e0 / n, "gsd": gsd, "gap_pair": gap,
        "lowest_energies": [float(x) for x in ev], "wall_s": time.time() - t0,
    }


# ----------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--L", type=int, required=True)
    ap.add_argument("--mode", choices=["fluxfree", "fullspace"], default="fluxfree")
    ap.add_argument("--k", type=int, default=8)
    ap.add_argument("--solver", choices=["auto", "eigsh", "lobpcg"], default="auto")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.mode == "fluxfree":
        # guard: refuse to allocate a vector bigger than can plausibly fit
        k = fluxfree_setup(a.L)[2]
        need_gb = (1 << k) * 8 / 2**30
        print(f"[L={a.L}] flux-free vector need ~{need_gb:.1f} GB "
              f"(Lanczos needs several)", flush=True)
        res = solve_fluxfree(a.L, k=a.k, solver=a.solver)
    else:
        res = solve_fullspace(a.L, k=a.k)

    print(json.dumps(res), flush=True)
    return res


if __name__ == "__main__":
    main()
