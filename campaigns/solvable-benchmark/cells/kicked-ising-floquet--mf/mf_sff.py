#!/usr/bin/env python3
"""Weiss mean-field spectral form factor (SFF) for the self-dual kicked Ising
Floquet model  —  solvable-benchmark cell  kicked-ising-floquet x mf.

MODEL (ORACLE.md):  U_F = e^{-iH_K} e^{-iH_I},  PBC,
    H_I = J Sum sz_j sz_{j+1} + Sum h_j sz_j ,  H_K = b Sum sx_j ,  J=b=pi/4.
OBSERVABLE (exact target):  disorder-averaged SFF
    K(t) = < |tr U_F^t[h]|^2 >_h    ->  2t-1  (odd t<=5),  2t (odd t>=7)   [BKP2018].

MEAN-FIELD ROUTE (method-mf card, scope line 29: "Mean-field decoupling of spin
models (Weiss mean-field theory)").  Weiss-decouple the Ising bond
    sz_j sz_{j+1} -> m_j sz_{j+1} + sz_j m_{j+1} - m_j m_{j+1},   m_j = <sz_j>.
The SFF is an INFINITE-TEMPERATURE trace (all 2^L states weighted equally), so
the self-consistent order parameter is m_j = tr(sz_j)/tr(I) = 0.  The decoupled
Floquet operator is then a PRODUCT over sites:
    U_F^mf = ⊗_j u_j ,   u_j = e^{-i b sx} e^{-i h_j sz} ,  b = pi/4 .
Each u_j in SU(2)  =>  tr(u_j^t) = 2 cos(alpha_j t),  cos alpha_j = cos(b) cos(h_j).
tr(U_F^mf)^t = ⊗ => prod_j 2cos(alpha_j t)  (real),  so
    K^mf(t) = < prod_j 4 cos^2(alpha_j t) >_h = g(t)^L   (h_j i.i.d.),
    g(t) = < 4 cos^2(alpha t) >_h  = 2 + 2 <T_{2t}(cos b cos h)>_h   (a SINGLE-SITE
    average, hence EXACT RATIONAL for b=pi/4:  g = 1, 3/2, 5/2, 19/8, 13/8, ...).

Consequences (the honest benchmark result):
  * t=1: g(1)=1  =>  K^mf(1) = 1 for ALL L, matching the exact SFF 2*1-1 = 1.
  * t>=2: g(t) != 1  =>  K^mf(t) = g(t)^L DIVERGES exponentially in L (or -> N=2^L),
    with NO thermodynamic limit, whereas the exact SFF is L-independent (2t-1).
    Mean field discards the many-body level correlations that ARE the RMT ramp;
    it has no handle on the many-body-chaos content of the SFF.

This script (numpy only) computes, on `--cores` workers:
  (A) g(t) exactly by high-resolution quadrature + a massive single-site disorder
      Monte Carlo cross-check (parallel), and K^mf(t)=g(t)^L over an L ladder.
  (B) a direct L-site product Monte Carlo  < prod_j 4cos^2(alpha_j t) >  at several
      L (oracle sizes 8,10 and larger) with a 4-sub-batch band (oracle methodology),
      to confirm g^L at small L and to LOCATE the L where naive disorder MC stops
      recovering g^L (log-normal tail / variance explosion) -- the honest frontier
      of MC-estimability for this factorized observable.
Writes a JSON manifest with everything.
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

B = np.pi / 4
COSB = np.cos(B)          # = 1/sqrt(2)


# ---------------------------------------------------------------------------
# g(t) = <4 cos^2(alpha t)>_h,  cos alpha = cos(b) cos(h),  h ~ U(-pi,pi).
# ---------------------------------------------------------------------------
def g_exact_quad(tmax, npts=20_000_001, cosb=COSB):
    """High-resolution deterministic quadrature for g(t), t=1..tmax."""
    h = np.linspace(-np.pi, np.pi, npts)
    alpha = np.arccos(np.clip(cosb * np.cos(h), -1.0, 1.0))
    trap = np.trapz if hasattr(np, "trapz") else np.trapezoid
    return {t: float(trap(4.0 * np.cos(alpha * t) ** 2, h) / (2 * np.pi))
            for t in range(1, tmax + 1)}


def _g_mc_chunk(args):
    """One worker: `n` single-site samples -> partial sums of 4cos^2(alpha t)."""
    n, tmax, seed, cosb, chunk = args
    rng = np.random.default_rng(seed)
    s = np.zeros(tmax + 1)
    ss = np.zeros(tmax + 1)          # for variance
    done = 0
    while done < n:
        m = min(chunk, n - done)
        h = rng.uniform(-np.pi, np.pi, m)
        alpha = np.arccos(np.clip(cosb * np.cos(h), -1.0, 1.0))
        for t in range(1, tmax + 1):
            v = 4.0 * np.cos(alpha * t) ** 2
            s[t] += v.sum()
            ss[t] += (v * v).sum()
        done += m
    return n, s, ss


def g_mc_parallel(tmax, nsamp, cores, seed, cosb=COSB, chunk=5_000_000):
    """Massive single-site disorder MC for g(t), parallel over `cores`."""
    per = nsamp // cores
    tasks = [(per, tmax, seed + 100 * w, cosb, chunk) for w in range(cores)]
    tot_n = 0
    S = np.zeros(tmax + 1)
    SS = np.zeros(tmax + 1)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=cores) as ex:
        for i, (n, s, ss) in enumerate(ex.map(_g_mc_chunk, tasks), 1):
            tot_n += n
            S += s
            SS += ss
            print(f"  [g-MC] worker {i}/{cores} done  N={tot_n:.3e}  "
                  f"elapsed={time.time()-t0:.1f}s", flush=True)
    g = {t: S[t] / tot_n for t in range(1, tmax + 1)}
    # standard error of the mean
    gerr = {}
    for t in range(1, tmax + 1):
        var = SS[t] / tot_n - g[t] ** 2
        gerr[t] = float(np.sqrt(max(var, 0.0) / tot_n))
    return {t: float(g[t]) for t in g}, gerr, int(tot_n)


# ---------------------------------------------------------------------------
# Direct L-site product MC:  K^mf(t) = < prod_j 4 cos^2(alpha_j t) >_h .
# ---------------------------------------------------------------------------
def _prod_chunk(args):
    """One worker: `nr` realizations of the L-site product for each t (vectorized,
    chunked over realizations to cap memory)."""
    L, nr, tmax, seed, cosb = args
    rng = np.random.default_rng(seed)
    rows = max(1, 2_000_000 // max(L, 1))             # cache-friendly (rows*L)~2e6
    acc = np.zeros((nr, tmax + 1))
    done = 0
    while done < nr:
        m = min(rows, nr - done)
        h = rng.uniform(-np.pi, np.pi, (m, L))
        alpha = np.arccos(np.clip(cosb * np.cos(h), -1.0, 1.0))   # (m, L)
        for t in range(1, tmax + 1):
            acc[done:done + m, t] = np.prod(4.0 * np.cos(alpha * t) ** 2, axis=1)
        done += m
    return acc


def prod_mc_parallel(L, nreal, tmax, cores, seed, cosb=COSB):
    """Direct product-form SFF at chain length L; returns mean + 4-subbatch band."""
    per = max(1, nreal // cores)
    tasks = [(L, per, tmax, seed + 7919 * w, cosb) for w in range(cores)]
    with ProcessPoolExecutor(max_workers=cores) as ex:
        parts = list(ex.map(_prod_chunk, tasks))
    per_real = np.concatenate(parts, axis=0)          # (n_eff, tmax+1)
    mean = per_real.mean(0)
    subs = np.array_split(per_real, 4)
    band = np.array([sub.mean(0) for sub in subs]).std(0)
    return mean, band, per_real.shape[0]


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tmax", type=int, default=5)
    ap.add_argument("--nsamp-g", type=float, default=2e10,
                    help="total single-site MC samples for g(t)")
    ap.add_argument("--nreal-prod", type=float, default=4e6,
                    help="realizations for the direct product MC per L")
    ap.add_argument("--Lvals", type=str, default="8,10,16,20,30,50,80,120,200,512",
                    help="L ladder for K^mf=g^L (analytic)")
    ap.add_argument("--Lprod", type=str, default="8,10,16,20,30,50,80,120",
                    help="L values for the direct product MC crossover study")
    ap.add_argument("--cores", type=int, default=os.cpu_count())
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=str, default="manifest.json")
    args = ap.parse_args()

    tmax = args.tmax
    cores = args.cores
    Lvals = [int(x) for x in args.Lvals.split(",")]
    Lprod = [int(x) for x in args.Lprod.split(",")]
    nsamp_g = int(args.nsamp_g)
    nreal_prod = int(args.nreal_prod)
    exact_ramp = {t: (2 * t - 1 if t <= 5 else 2 * t) for t in range(1, tmax + 1)}

    print(f"=== MF SFF: cores={cores}  tmax={tmax}  nsamp_g={nsamp_g:.2e}  "
          f"nreal_prod={nreal_prod:.2e} ===", flush=True)
    t_start = time.time()

    # (A) g(t): exact quadrature + massive MC cross-check
    print("[A] g(t) exact quadrature ...", flush=True)
    g_quad = g_exact_quad(tmax)
    for t in range(1, tmax + 1):
        print(f"    g({t}) = {g_quad[t]:.10f}", flush=True)
    print(f"[A] g(t) parallel MC (N={nsamp_g:.2e}) ...", flush=True)
    g_mc, g_mc_err, g_n = g_mc_parallel(tmax, nsamp_g, cores, args.seed)

    # K^mf(t) = g(t)^L over the ladder (log10 for overflow safety)
    K_mf = {}
    for L in Lvals:
        K_mf[L] = {}
        for t in range(1, tmax + 1):
            log10K = L * np.log10(g_quad[t]) if g_quad[t] > 0 else -np.inf
            val = float(g_quad[t] ** L) if log10K < 300 else None
            K_mf[L][t] = {"value": val, "log10": float(log10K),
                          "oracle": exact_ramp[t],
                          "rel_err": (abs(val - exact_ramp[t]) / exact_ramp[t]
                                      if val is not None else float("inf"))}

    # Assemble the manifest with part-A results and write it NOW (incremental:
    # a later timeout/kill can never lose the essential K^mf=g^L result).
    manifest = {
        "cell": "kicked-ising-floquet--mf",
        "software": "Weiss mean-field SFF, pure-numpy, cell-private venv",
        "model": "self-dual kicked Ising Floquet (J=b=pi/4, PBC, longitudinal disorder h~U(-pi,pi))",
        "observable": "K(t) = <|tr U_F^t|^2>_h  (spectral form factor)",
        "method": "Weiss mean-field decoupling; infinite-temperature order parameter m=0; "
                  "U_F factorizes -> K^mf(t)=g(t)^L, g(t)=<4cos^2(alpha t)>_h single-site",
        "b": B, "tmax": tmax, "seed": args.seed, "cores": cores,
        "exact_ramp_2t_minus_1": exact_ramp,
        "g_exact_quad": g_quad,
        "g_mc": g_mc, "g_mc_err": g_mc_err, "g_mc_nsamp": g_n,
        "K_mf_gL": K_mf,
        "prod_mc": {},
        "status": "partA_done",
        "runtime_s": time.time() - t_start,
    }

    def dump():
        with open(args.out, "w") as f:
            json.dump(manifest, f, indent=2)
    dump()
    print(f"[A] manifest written (part A) -> {args.out}", flush=True)

    # (B) direct product MC crossover study; write manifest after EACH L.
    print("[B] direct product-form MC across L ...", flush=True)
    for L in Lprod:
        mean, band, neff = prod_mc_parallel(L, nreal_prod, tmax, cores, args.seed)
        manifest["prod_mc"][L] = {
            "neff": int(neff),
            "mean": {t: float(mean[t]) for t in range(1, tmax + 1)},
            "band": {t: float(band[t]) for t in range(1, tmax + 1)},
            "g_pow_L": {t: float(g_quad[t] ** L) for t in range(1, tmax + 1)},
            "mc_over_gL": {t: float(mean[t] / g_quad[t] ** L) for t in range(1, tmax + 1)}}
        manifest["runtime_s"] = time.time() - t_start
        dump()
        print(f"    L={L:4d} neff={neff:.2e}  "
              + "  ".join(f"t{t}:mc/gL={manifest['prod_mc'][L]['mc_over_gL'][t]:.3f}"
                          for t in (1, 3, 5)) + "  [manifest updated]", flush=True)

    runtime = time.time() - t_start
    manifest["status"] = "done"
    manifest["runtime_s"] = runtime
    dump()
    print(f"=== done in {runtime:.1f}s -> {args.out} ===", flush=True)

    # human summary
    print("\n--- SUMMARY: K^mf(t)=g(t)^L vs exact SFF (2t-1) ---", flush=True)
    for L in (8, 10, 512):
        if L in K_mf:
            row = "  ".join(
                f"t{t}: K^mf={K_mf[L][t]['value'] if K_mf[L][t]['value'] is not None else '1e'+format(K_mf[L][t]['log10'],'.0f')}"
                f"/exact{exact_ramp[t]}" for t in (1, 3, 5))
            print(f"  L={L}:  {row}", flush=True)


if __name__ == "__main__":
    main()
