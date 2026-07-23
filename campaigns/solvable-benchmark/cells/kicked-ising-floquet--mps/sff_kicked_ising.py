#!/usr/bin/env python3
"""Spectral form factor K(t)=<|tr U_F^t|^2>_h of the self-dual kicked Ising
Floquet model, via MPO / transfer-matrix contraction of the Floquet circuit.

Model (matches .knowledge/solvable/kicked-ising-floquet/oracle.py):
    U_F = e^{-i b Sum sx_j} . e^{-i(J Sum sz_j sz_{j+1} + Sum h_j sz_j)},  PBC,
    self-dual point J = b = pi/4,  h_j ~ U(-pi, pi) i.i.d. (quenched).

Method (method-mps: "MPO application of the Floquet circuit"). U_F is an EXACT
bond-dimension-2 MPO (Ising e^{-iJ ZZ}=cosJ - i sinJ Z@Z factorizes rank-2; kick
and field are bond-1). The trace of U_F^t is a tensor-network contraction of that
MPO, taken two equivalent ways:

  ROUTE A  (time-direction MPO-trace; Monte-Carlo disorder average; finite L).
    Reorganize the L x t space-time network by space columns w_j=(s^0_j..s^{t-1}_j)
    in {+-1}^t (2^t temporal states). Then
        tr U_F^t = tr[ prod_{j=1}^L T_j ],   T_j[w,w'] = A(w) e^{-i h_j M(w)} G(w,w')
    with A(w)=prod_tau k[w^{tau+1},w^tau]  (kick, periodic in time),
         M(w)=sum_tau s^tau              (column magnetization),
         G(w,w')=e^{-iJ (w.w')}          (Ising coupling to next column).
    Each T_j is 2^t x 2^t; the ring product is O(L * 2^{3t}) per realization.
    K(t) = mean over nreal i.i.d. field draws of |tr U_F^t|^2. Direct numerics,
    a genuine size axis L, cross-checks Route B.

  ROUTE B  (space-direction dual transfer matrix; analytic disorder average; ANY L).
    K(t) = <|tr U_F^t|^2>_h = Tr[ T2^L ], where T2 is the 2^{2t} x 2^{2t} folded
    (forward (x) backward) space transfer matrix with the field average done
    EXACTLY: <e^{-i h (M(w)-M(u))}>_{h~U(-pi,pi)} = delta_{M(w),M(u)}, so
        T2[(w,u),(w',u')] = A(w) conj(A(u)) delta_{M(w),M(u)} G(w,w') conj(G(u,u')).
    Tr[T2^L] = sum_i lambda_i^L (eigenvalues of T2). Exact for every L; cost is
    independent of L, so L -> infinity (thermodynamic limit) is reached exactly:
    the leading unit-modulus eigenvalues give K(t) -> 2t-1 (Bertini-Kos-Prosen,
    odd t <= 5). This is the LARGEST achievable size for this observable.

Oracle validation: Route A reproduces the dense-ED oracle per-realization to
machine precision on the same RNG stream; Route B (exact <K>) matches the
oracle's large-nreal Monte-Carlo at finite L and -> 2t-1 as L -> infinity.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.linalg import expm

X = np.array([[0, 1], [1, 0]], complex)
JSD = np.pi / 4          # self-dual Ising coupling
BSD = np.pi / 4          # self-dual transverse kick


# --- shared temporal pieces (depend only on t, J, b; not on h or L) ---------

def temporal_pieces(t, J=JSD, b=BSD):
    """A[w] (kick weight), M[w] (magnetization), G[w,w']=exp(-iJ w.w') for the
    2^t temporal-history states w. Bit tau of w is the spin s^tau (0->+1,1->-1)."""
    k = expm(-1j * b * X)                                   # e^{-i b sx}, symmetric
    d = 2 ** t
    bits = (np.arange(d)[:, None] >> np.arange(t)[None, :]) & 1     # (d, t)
    s = 1 - 2 * bits                                                # +-1 spins
    A = np.ones(d, complex)
    for tau in range(t):                                   # <s^{tau+1}|K|s^tau>, periodic
        A *= k[bits[:, (tau + 1) % t], bits[:, tau]]
    M = s.sum(1)                                           # sum_tau s^tau, integer in [-t,t]
    G = np.exp(-1j * J * (s @ s.T))                        # (d,d)
    return A, M, G


# --- Route A: time-direction MPO-trace, Monte-Carlo disorder average --------

def sff_mc(L, nreal, tmax, seed, J=JSD, b=BSD, ts=None, progress_every=0):
    """K(t) for t in `ts` (default all odd t<=tmax) by Monte-Carlo over nreal
    i.i.d. field realizations. Uses the SAME RNG stream as the oracle
    (default_rng(seed); h=rng.uniform(-pi,pi,L) per realization) so a same-seed
    run reproduces the oracle per realization."""
    ts = ts or [t for t in range(1, tmax + 1) if t % 2 == 1]
    pieces = {t: temporal_pieces(t, J, b) for t in ts}
    rng = np.random.default_rng(seed)
    acc = {t: 0.0 for t in ts}                             # running sum of |tr|^2
    for r in range(nreal):
        h = rng.uniform(-np.pi, np.pi, L)
        for t in ts:
            A, M, G = pieces[t]
            phase = np.exp(-1j * np.outer(h, M))           # (L, 2^t): e^{-i h_j M(w)}
            Mmat = (A[None, :] * phase)[:, :, None] * G[None, :, :]   # T_j[w,w'] stack (L,2^t,2^t)
            P = Mmat[0]
            for j in range(1, L):
                P = P @ Mmat[j]
            acc[t] += abs(np.trace(P)) ** 2
        if progress_every and (r + 1) % progress_every == 0:
            cur = {t: acc[t] / (r + 1) for t in ts}
            print(f"  [mc] real {r+1}/{nreal}  " +
                  "  ".join(f"K{t}={cur[t]:.4f}" for t in ts), flush=True)
    return {t: acc[t] / nreal for t in ts}


# --- Route A parallel: realizations are embarrassingly parallel -------------

def _mc_worker(args):
    L, nreal, tmax, seed, ts = args
    return sff_mc(L, nreal, tmax, seed, ts=ts)


def sff_mc_parallel(L, nreal, tmax, seed, ts, procs, n_chunks=None):
    """Route A over `procs` processes. Split nreal into n_chunks independent-seed
    chunks; grand mean = mean of chunk means; band = std(chunk means)/sqrt(n_chunks)
    (standard error, mirroring the oracle's sub-batch band). Streams progress."""
    import multiprocessing as mp
    n_chunks = n_chunks or 8 * procs
    per = max(1, nreal // n_chunks)
    tasks = [(L, per, tmax, seed + 7919 * i, ts) for i in range(n_chunks)]
    got = []
    with mp.Pool(procs) as pool:
        for i, cm in enumerate(pool.imap_unordered(_mc_worker, tasks), 1):
            got.append(cm)
            if i % max(1, n_chunks // 20) == 0 or i == n_chunks:
                cur = {t: float(np.mean([c[t] for c in got])) for t in ts}
                print(f"  [mc-par] {i}/{n_chunks} chunks ({i*per} real)  " +
                      "  ".join(f"K{t}={cur[t]:.4f}" for t in ts), flush=True)
    out = {t: float(np.mean([c[t] for c in got])) for t in ts}
    band = {t: float(np.std([c[t] for c in got]) / np.sqrt(n_chunks)) for t in ts}
    return out, band, per * n_chunks


# --- Route B: space-direction folded transfer matrix, exact any L -----------

def _T2(t, J=JSD, b=BSD):
    A, M, G = temporal_pieces(t, J, b)
    d = 2 ** t
    delta = (M[:, None] == M[None, :]).astype(complex)     # delta_{M(w),M(u)}
    pref = (A[:, None] * np.conj(A)[None, :]) * delta       # (d,d) over (w,u)
    T2 = (pref[:, :, None, None]
          * G[:, None, :, None]
          * np.conj(G)[None, :, None, :]).reshape(d * d, d * d)
    return T2


def sff_exact(t, L, J=JSD, b=BSD):
    """Exact disorder-averaged K(t) = Tr[T2^L] for any L (L may be np.inf)."""
    ev = np.linalg.eigvals(_T2(t, J, b))
    if np.isinf(L):
        tol = 1e-9                                          # count unit-modulus eigenvalues
        return float(np.sum(ev[np.abs(np.abs(ev) - 1.0) < tol]).real)
    return float(np.sum(ev ** L).real)


# --- driver -----------------------------------------------------------------

def _load_oracle(oracle_path):
    import importlib.util
    p = Path(oracle_path).resolve()
    sys.path.insert(0, str(p.parents[1]))                  # for the _lib import
    spec = importlib.util.spec_from_file_location("kif_oracle", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cmd_validate(a):
    """Bug gate: Route A (MC) == oracle dense-ED per realization; Route B (exact)
    == oracle large-nreal MC, at L=8,10."""
    orc = _load_oracle(a.oracle)
    out = {"mode": "validate", "checks": []}
    for L in [8, 10]:
        ts = [1, 3, 5]
        Kmc = sff_mc(L, a.nreal, 5, a.seed, ts=ts)
        Korc, _ = orc.spectral_form_factor(L, np.pi / 4, a.nreal, 5, seed=a.seed)
        Kex = {t: sff_exact(t, L) for t in ts}
        for t in ts:
            d_mc = abs(Kmc[t] - Korc[t])
            print(f"L={L} t={t}: RouteA-MC={Kmc[t]:.10f}  oracle-ED={Korc[t]:.10f}  "
                  f"|diff|={d_mc:.2e}   RouteB-exact Tr[T2^L]={Kex[t]:.6f}", flush=True)
            out["checks"].append({"L": L, "t": t, "routeA_mc": Kmc[t],
                                  "oracle_ed": Korc[t], "abs_diff": d_mc,
                                  "routeB_exact": Kex[t]})
    # exact thermodynamic limit
    print("--- Route B thermodynamic limit L->inf (BKP 2t-1) ---", flush=True)
    for t in [1, 3, 5]:
        kinf = sff_exact(t, np.inf)
        print(f"t={t}: K(inf)={kinf:.12f}   BKP 2t-1={2*t-1}", flush=True)
        out.setdefault("Linf", {})[str(t)] = kinf
    Path(a.out).write_text(json.dumps(out, indent=2))
    print(f"wrote {a.out}", flush=True)


def cmd_frontier(a):
    """Largest size: Route B exact K(t)=Tr[T2^L] at L->inf and a finite-L ladder;
    Route A MC cross-check at a large finite L."""
    ts = [1, 3, 5]
    out = {"mode": "frontier", "seed": a.seed}
    t0 = time.time()
    # Route B exact ladder incl. thermodynamic limit
    ladder = [16, 32, 64, 128, 256, 1024, 4096, 65536, 10**6, 10**9]
    out["routeB_exact"] = {}
    for L in ladder + [np.inf]:
        Kex = {t: sff_exact(t, L) for t in ts}
        key = "inf" if np.isinf(L) else str(L)
        out["routeB_exact"][key] = Kex
        print(f"[exact] L={key:>10}: K1,3,5 = {Kex[1]:.10f} {Kex[3]:.10f} {Kex[5]:.10f}", flush=True)
    # Route A direct MPO-trace cross-check at a large finite L, parallel over cores
    if a.mc_L:
        print(f"--- Route A direct MPO-trace: L={a.mc_L}, nreal={a.nreal}, "
              f"procs={a.procs} ---", flush=True)
        Kmc, band, ntot = sff_mc_parallel(a.mc_L, a.nreal, 5, a.seed, ts, a.procs)
        Kex_at = {t: sff_exact(t, a.mc_L) for t in ts}
        out["routeA_mc"] = {"L": a.mc_L, "nreal": ntot, "procs": a.procs,
                            "K": Kmc, "band": band, "routeB_exact_same_L": Kex_at}
        for t in ts:
            print(f"L={a.mc_L} t={t}: RouteA-MC={Kmc[t]:.5f} +-{band[t]:.5f}  "
                  f"RouteB-exact={Kex_at[t]:.5f}  BKP={2*t-1}", flush=True)
    out["wall_s"] = time.time() - t0
    Path(a.out).write_text(json.dumps(out, indent=2))
    print(f"wrote {a.out}  (wall {out['wall_s']:.1f}s)", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--oracle", default=".knowledge/solvable/kicked-ising-floquet/oracle.py")
    v.add_argument("--nreal", type=int, default=2000)
    v.add_argument("--seed", type=int, default=7)
    v.add_argument("--out", default="validate_out.json")
    v.set_defaults(func=cmd_validate)
    f = sub.add_parser("frontier")
    f.add_argument("--mc-L", type=int, default=2048)
    f.add_argument("--nreal", type=int, default=100000)
    f.add_argument("--procs", type=int, default=64)
    f.add_argument("--seed", type=int, default=7)
    f.add_argument("--out", default="frontier_out.json")
    f.set_defaults(func=cmd_frontier)
    args = ap.parse_args()
    args.func(args)
