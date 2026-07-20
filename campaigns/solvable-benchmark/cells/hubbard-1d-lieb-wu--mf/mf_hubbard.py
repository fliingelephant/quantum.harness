"""Mean-field (unrestricted Hartree-Fock) for the half-filled 1D Hubbard chain.

Model (Lieb-Wu oracle conventions, t=1, PBC, half filling):
    H = -t Σ_{iσ}(c†_{iσ}c_{i+1σ}+h.c.) + U Σ_i n_{i↑}n_{i↓}

Mean field = the canonical spin-density-wave (Néel) unrestricted Hartree-Fock.
Decouple U n↑n↓ in the magnetic channel with a two-sublattice order parameter
    ⟨n_{iσ}⟩ = 1/2 + σ(-1)^i m_s          (σ = +1 for ↑, -1 for ↓),
so the staggered field Δ = U m_s couples k to k+π. Per spin the Bloch matrix is
[[ε_k, ∓Δ],[∓Δ, -ε_k]] with ε_k = -2 cos k, eigenvalues ±sqrt(ε_k²+Δ²). At half
filling the lower band is filled for both spins. The variational energy per site
(a rigorous upper bound on the exact ground state, since ↑/↓ are independent
determinants so ⟨n↑n↓⟩=⟨n↑⟩⟨n↓⟩ by Wick) is

    e_MF(Δ) = U/4 + Δ²/U - (1/L) Σ_{m=0}^{L-1} sqrt(4 cos²(k_m) + Δ²),  k_m = 2π m/L

and self-consistency (∂e_MF/∂Δ = 0) is the SDW gap equation
    (U/2)·(1/L) Σ_m 1/sqrt(4 cos²(k_m) + Δ²) = 1.

Because the interaction is diagonalized in momentum space, the whole SCF is a
scalar gap equation whose only L-dependence is the k-mesh — an O(L) Brillouin-zone
sum. That is what lets mean field reach astronomically large L (physics frozen by
L~10^4; the bias vs the exact Lieb-Wu e0 is the intrinsic mean-field error).

The BZ sum is chunked (never materialises the full mesh) and optionally sharded
across processes, so L up to ~10^12 is a memory-light, embarrassingly parallel job.
k_m is built as 2π·(m/L) with the fraction first, so cos stays argument-reduced
and accurate even at m ~ 10^12.
"""
import argparse
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

# ----------------------------------------------------------------------------
# Brillouin-zone partial sums.  For a contiguous mesh index range [m0, m1) it
# returns (Σ 1/sqrt(4cos²k+Δ²), Σ sqrt(4cos²k+Δ²), count), accumulated in
# cache-sized sub-chunks with numpy pairwise summation for accuracy.
# ----------------------------------------------------------------------------

def _bz_partials(m0, m1, L, Delta2, sub=1 << 22, want_energy=True):
    s_inv = 0.0   # Σ 1/sqrt   (gap equation)
    s_eng = 0.0   # Σ sqrt     (band energy)
    m = m0
    two_pi = 2.0 * math.pi
    while m < m1:
        b = min(m + sub, m1)
        idx = np.arange(m, b, dtype=np.float64)
        k = (idx / L) * two_pi              # fraction first -> argument-reduced
        c2 = 4.0 * np.cos(k) ** 2
        root = np.sqrt(c2 + Delta2)
        s_inv += float(np.sum(1.0 / root))
        if want_energy:
            s_eng += float(np.sum(root))
        m = b
    return s_inv, s_eng, (m1 - m0)


def _shard_ranges(L, n):
    """Split [0, L) into n nearly equal contiguous integer ranges."""
    edges = [ (L * i) // n for i in range(n + 1) ]
    return list(zip(edges[:-1], edges[1:]))


def bz_sums(L, Delta, n_workers=1, sub=1 << 22, want_energy=True):
    """(mean 1/sqrt, mean sqrt) over the full L-point mesh; parallel over shards."""
    Delta2 = float(Delta) ** 2
    if n_workers <= 1:
        s_inv, s_eng, _ = _bz_partials(0, L, L, Delta2, sub, want_energy)
    else:
        ranges = _shard_ranges(L, n_workers)
        s_inv = s_eng = 0.0
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            futs = [ex.submit(_bz_partials, a, b, L, Delta2, sub, want_energy)
                    for a, b in ranges]
            parts_inv, parts_eng = [], []
            for f in futs:
                pi, pe, _ = f.result()
                parts_inv.append(pi); parts_eng.append(pe)
        s_inv = math.fsum(parts_inv)          # stable across shard partials
        s_eng = math.fsum(parts_eng)
    return s_inv / L, s_eng / L


def e_mf(U, L, Delta, mean_sqrt=None, n_workers=1, sub=1 << 22):
    if mean_sqrt is None:
        _, mean_sqrt = bz_sums(L, Delta, n_workers, sub, want_energy=True)
    hartree = Delta * Delta / U if U != 0.0 else 0.0   # = U·m_s²
    return U / 4.0 + hartree - mean_sqrt


# ----------------------------------------------------------------------------
# Self-consistent solution of the SDW gap equation by Newton's method.
# g(Δ)=(U/2)·mean(1/sqrt)-1 ; each step needs mean(1/sqrt) and its derivative
# mean(-Δ/(4cos²k+Δ²)^{3/2}).  A generic start (thermodynamic guess) converges
# in a handful of steps — a genuine self-consistent solution at each L.
# ----------------------------------------------------------------------------

def _bz_gap_and_deriv(m0, m1, L, Delta, sub=1 << 22):
    Delta2 = Delta * Delta
    s_inv = 0.0
    s_der = 0.0
    m = m0
    two_pi = 2.0 * math.pi
    while m < m1:
        b = min(m + sub, m1)
        idx = np.arange(m, b, dtype=np.float64)
        k = (idx / L) * two_pi
        d = 4.0 * np.cos(k) ** 2 + Delta2
        r = np.sqrt(d)
        s_inv += float(np.sum(1.0 / r))
        s_der += float(np.sum(1.0 / (d * r)))     # Σ (4cos²k+Δ²)^{-3/2}
        m = b
    return s_inv, s_der, (m1 - m0)


def _gap_g_gp(U, L, Delta, n_workers, sub):
    """g(Δ)=(U/2)mean(1/sqrt)-1 and g'(Δ)."""
    if n_workers <= 1:
        s_inv, s_der, _ = _bz_gap_and_deriv(0, L, L, Delta, sub)
    else:
        ranges = _shard_ranges(L, n_workers)
        pis, pds = [], []
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            futs = [ex.submit(_bz_gap_and_deriv, a, b, L, Delta, sub) for a, b in ranges]
            for f in futs:
                pi, pd, _ = f.result()
                pis.append(pi); pds.append(pd)
        s_inv = math.fsum(pis); s_der = math.fsum(pds)
    mean_inv = s_inv / L
    mean_der = s_der / L
    g = 0.5 * U * mean_inv - 1.0
    gp = -0.5 * U * Delta * mean_der              # d/dΔ mean(1/sqrt) = -Δ mean(d^{-3/2})
    return g, gp, mean_inv


def neel_uhf(U, L, n_workers=1, sub=1 << 22, tol=1e-13, max_iter=60,
             Delta0=None, progress_every=0, log=print):
    """Self-consistent SDW-UHF for the half-filled Hubbard chain at size L.

    Returns dict with Delta, m_s, e_mf, n_iter, gap_residual, per-pass timing.
    """
    t0 = time.time()
    # thermodynamic-ish starting guess (weak-coupling SDW gap ~ 8 e^{-2π/U})
    if Delta0 is None:
        Delta = max(0.05, 8.0 * math.exp(-2.0 * math.pi / U))
    else:
        Delta = float(Delta0)
    resid = float("inf")
    it = 0
    for it in range(1, max_iter + 1):
        g, gp, mean_inv = _gap_g_gp(U, L, Delta, n_workers, sub)
        resid = abs(g)
        if progress_every and (it % progress_every == 0 or it == 1):
            log(f"PROGRESS iter={it} Delta={Delta:.12f} gap_g={g:.3e} "
                f"elapsed={time.time()-t0:.1f}s", flush=True)
        if resid < tol:
            break
        step = g / gp if gp != 0 else 0.0
        newD = Delta - step
        if newD <= 0:                              # keep in the AFM basin
            newD = 0.5 * Delta
        Delta = newD
    # energy pass at the converged gap
    _, mean_sqrt = bz_sums(L, Delta, n_workers, sub, want_energy=True)
    e = U / 4.0 + Delta * Delta / U - mean_sqrt
    return {
        "U": U, "L": L, "Delta": Delta, "m_s": Delta / U, "e_mf": e,
        "n_iter": it, "gap_residual": resid, "wall_s": time.time() - t0,
        "n_workers": n_workers,
    }


# ----------------------------------------------------------------------------
# Small-L real-space *free* UHF (site-resolved, unconstrained pattern) — a bug
# gate that confirms the collinear Néel pattern is what UHF actually finds and
# that its energy matches the momentum-space formula and bounds the exact ED.
# ----------------------------------------------------------------------------

def realspace_uhf(U, L, tol=1e-11, max_iter=2000, mix=0.5, seed=0):
    """Free collinear UHF on an L-site PBC ring. Returns (E/L, staggered m)."""
    rng = np.random.default_rng(seed)
    # hopping matrix (PBC)
    T = np.zeros((L, L))
    for i in range(L):
        j = (i + 1) % L
        T[i, j] -= 1.0; T[j, i] -= 1.0
    n_up = 0.5 + 0.3 * ((-1) ** np.arange(L)) + 0.01 * rng.standard_normal(L)
    n_dn = 1.0 - n_up
    Nf = L // 2
    e_old = 0.0
    for _ in range(max_iter):
        H_up = T + np.diag(U * n_dn)
        H_dn = T + np.diag(U * n_up)
        wu, vu = np.linalg.eigh(H_up)
        wd, vd = np.linalg.eigh(H_dn)
        nu = np.sum(vu[:, :Nf] ** 2, axis=1)
        nd = np.sum(vd[:, :Nf] ** 2, axis=1)
        n_up = (1 - mix) * n_up + mix * nu
        n_dn = (1 - mix) * n_dn + mix * nd
        E = float(np.sum(wu[:Nf]) + np.sum(wd[:Nf]) - U * np.sum(n_up * n_dn))
        if abs(E - e_old) < tol:
            e_old = E
            break
        e_old = E
    m_stag = float(np.mean((-1) ** np.arange(L) * 0.5 * (n_up - n_dn)))
    return e_old / L, m_stag


# ----------------------------------------------------------------------------
# Thermodynamic-limit mean field via quadrature (independent cross-check).
# ----------------------------------------------------------------------------

def neel_uhf_thermo(U):
    from scipy.integrate import quad
    from scipy.optimize import brentq

    def mean_inv(D):
        val, _ = quad(lambda k: 1.0 / math.sqrt(4.0 * math.cos(k) ** 2 + D * D),
                      0.0, math.pi, limit=200)
        return val / math.pi

    def band(D):
        val, _ = quad(lambda k: math.sqrt(4.0 * math.cos(k) ** 2 + D * D),
                      0.0, math.pi, limit=200)
        return val / math.pi

    if 0.5 * U * mean_inv(1e-9) <= 1.0:
        D = 0.0
    else:
        D = brentq(lambda D: 0.5 * U * mean_inv(D) - 1.0, 1e-9, 50.0, xtol=1e-14)
    e = U / 4.0 + D * D / U - band(D)
    return {"U": U, "Delta": D, "m_s": D / U, "e_mf": e}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--U", type=float, default=4.0)
    ap.add_argument("--L", type=float, required=True, help="number of sites (float ok, e.g. 1e9)")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--sub", type=int, default=(1 << 22))
    ap.add_argument("--progress-every", type=int, default=1)
    ap.add_argument("--tol", type=float, default=1e-13)
    ap.add_argument("--json", type=str, default="")
    args = ap.parse_args()
    L = int(round(args.L))
    print(f"[mf_hubbard] U={args.U} L={L} workers={args.workers} "
          f"sub={args.sub} host={os.uname().nodename}", flush=True)
    res = neel_uhf(args.U, L, n_workers=args.workers, sub=args.sub,
                   tol=args.tol, progress_every=args.progress_every)
    print(f"RESULT U={res['U']} L={L} Delta={res['Delta']:.12f} "
          f"m_s={res['m_s']:.12f} e_mf={res['e_mf']:.12f} "
          f"n_iter={res['n_iter']} gap_residual={res['gap_residual']:.3e} "
          f"wall_s={res['wall_s']:.2f} workers={res['n_workers']}", flush=True)
    if args.json:
        import json
        json.dump({**res, "L": L}, open(args.json, "w"), indent=2)
        print(f"wrote {args.json}", flush=True)
