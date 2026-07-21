#!/usr/bin/env python3
"""lmg--mf benchmark: Weiss mean field vs the exact collective-block oracle.

Model (.knowledge/solvable/lmg/ORACLE.md):
    H = -(J/N) S_x^2 - h S_z ,   S_a = (1/2) sum_i sigma^a_i ,   J=1, h=0.5 (broken phase, h<J).

METHOD = mean field (Weiss self-consistent field / spin-coherent product state),
per skills/method-mf/SKILL.md ("Weiss mean-field decoupling of spin models").
The LMG interaction is infinite-range with the Kac 1/N scaling, so the collective
spin S=(N/2) n_hat becomes classical as N->inf and MEAN FIELD IS EXACT in the
thermodynamic limit.  The self-consistent field is a single scalar equation, so
it is SIZE-INDEPENDENT:

    decouple  S_x^2 -> 2<S_x> S_x - <S_x>^2 ;  each spin sees b=(2 J m_x, 0, h),
    m_x=<s_x> per spin; the spin-1/2 ground state aligns with b, (m_x,m_z)=(1/2)(b_x,b_z)/|b|;
    e_MF = -J m_x^2 - h m_z          ( <S_x^2> ~ <S_x>^2 , the mean-field factorization ).

  broken (h<J):  m_x = sqrt(J^2-h^2)/(2J),  m_z = h/(2J),  e_MF = -J/4 - h^2/(4J).
  At J=1, h=0.5:  e_MF = -0.3125 ,  m_x = sqrt(3)/4 = 0.4330127  (= oracle sx_order_thermo).

ORACLE reference at finite N = lowest eigenvalue of the (N+1)-dim maximal-spin
(j=N/2) tridiagonal block, e0_per_spin(N) (oracle.py, eigh_tridiagonal).  We
reproduce it with a matrix-free float64 Sturm bisection (O(N) time, O(1) memory)
that matches eigh_tridiagonal to ~2e-15 and runs past its int32 stebz wall
(~5.4e8).  Empirically  e0_per_spin(N) = -0.3125 - 0.0669873/N + O(1/N^2), so

    rel_err(N) = |e_MF - e0_per_spin(N)| / |e0_per_spin(N)| = 0.2144 / N  ->  0.

The mean-field method has NO size wall; the frontier N is the largest exact
reference affordable under the wall cap, which tightens the confirmation that
mean field is asymptotically exact for LMG.

Usage:
    python lmg_mf_bench.py --N 100000000 [--h 0.5 --J 1.0] [--explicit] \
        [--explicit-chunk 100000000] [--cross-check] [--out manifest.json]
"""
import argparse
import json
import platform
import sys
import time

import numpy as np
from scipy.linalg import eigh_tridiagonal

try:
    import numba
    HAVE_NUMBA = True
except Exception:                       # let it crash later if the Sturm path is needed
    HAVE_NUMBA = False


# --------------------------------------------------------------------------- #
#  METHOD: Weiss mean field                                                    #
# --------------------------------------------------------------------------- #
def mean_field_single(J=1.0, h=0.5, tol=1e-16, maxit=100000):
    """Weiss single-site self-consistent field; scan a broken (+x) and a symmetric
    (z) seed and keep the lower-energy solution (the card's 'scan initial
    conditions' pitfall).  Size-INDEPENDENT.  Returns dict."""
    best = None
    for label, mx in (("broken", 0.4330127018922193), ("symmetric", 0.0)):
        mz = 0.25 if mx > 0 else 0.5
        it = 0
        for it in range(1, maxit + 1):
            bx, bz = 2.0 * J * mx, h
            b = (bx * bx + bz * bz) ** 0.5
            nmx = 0.5 * bx / b if b > 0.0 else 0.0
            nmz = 0.5 * bz / b if b > 0.0 else 0.5
            if abs(nmx - mx) < tol and abs(nmz - mz) < tol:
                mx, mz = nmx, nmz
                break
            mx, mz = nmx, nmz
        e = -J * mx * mx - h * mz
        sol = {"seed": label, "e": e, "mx": mx, "mz": mz, "iters": it}
        if best is None or e < best["e"]:
            best = sol
    return best


def mean_field_explicit(N, J=1.0, h=0.5, chunk=100_000_000, tol=1e-14, maxit=200, seed=0):
    """Explicit real-space Weiss SCF over N per-site spins (like tfim/aklt/toric--mf).

    Each site i is a classical spin-1/2 (|m_i|=1/2) with angle theta_i; the all-to-all
    LMG coupling makes the molecular field GLOBAL, b = (2J * mean_i m_x^i, 0, h), so the
    N spins relax to a common orientation.  Seeded with a per-site jittered +x tilt
    (broken branch), streamed in chunks -> O(chunk) memory, O(N * n_iter) time.
    Energy uses the exact per-state factorization e/N = -J (mean m_x)^2 - h (mean m_z)."""
    rng = np.random.default_rng(seed)
    theta0 = float(np.arccos(h / J)) if h < J else 0.0     # broken tilt (60 deg at h/J=0.5)
    theta = np.empty(N, dtype=np.float32)                  # genuine explicit lattice (4 B/site)
    for a in range(0, N, chunk):
        b = min(a + chunk, N)
        theta[a:b] = theta0 + np.float32(0.3) * (rng.random(b - a, dtype=np.float32) - np.float32(0.5))
    mx = mz = 0.0
    prev_theta = theta0
    it = 0
    for it in range(1, maxit + 1):
        sx = sz = 0.0
        for a in range(0, N, chunk):                       # chunked global-mean reduction
            th = theta[a:min(a + chunk, N)]
            sx += float(np.sin(th, dtype=np.float64).sum())
            sz += float(np.cos(th, dtype=np.float64).sum())
        mx, mz = 0.5 * sx / N, 0.5 * sz / N                # per-spin means (|m_i|=1/2)
        bx, bz = 2.0 * J * mx, h
        bmag = (bx * bx + bz * bz) ** 0.5
        new_theta = float(np.arctan2(bx, bz)) if bmag > 0 else 0.0   # common field angle
        if it > 1 and abs(new_theta - prev_theta) < tol:   # field angle stopped moving
            break
        prev_theta = new_theta
        for a in range(0, N, chunk):                       # chunked update -> all spins align to field
            theta[a:min(a + chunk, N)] = np.float32(new_theta)
    e = -J * mx * mx - h * mz
    del theta
    return {"e": e, "mx": mx, "mz": mz, "iters": it, "N": N, "mode": "store"}


def mean_field_explicit_stream(N, J=1.0, h=0.5, chunk=100_000_000, seed=0):
    """Streaming explicit real-space Weiss SCF: process N per-site jittered spins
    without storing them (O(chunk) memory, reaches any N).  The all-to-all field
    is global, so one streamed pass over the N per-site seeds fixes the global
    mean; the spins then align to the common field and scalar-iterate to
    self-consistency (broken branch).  Same -0.3125 as the single-site solution."""
    rng = np.random.default_rng(seed)
    theta0 = float(np.arccos(h / J)) if h < J else 0.0
    sx = sz = 0.0
    done = 0
    while done < N:                                        # iteration 1: stream N per-site seeds
        n = min(chunk, N - done)
        th = theta0 + 0.3 * (rng.random(n) - 0.5)
        sx += float(np.sin(th).sum())
        sz += float(np.cos(th).sum())
        done += n
    mx, mz = 0.5 * sx / N, 0.5 * sz / N
    it = 1
    for it in range(2, 1000):                              # spins now uniform: scalar SCF to convergence
        bx, bz = 2.0 * J * mx, h
        b = (bx * bx + bz * bz) ** 0.5
        th = float(np.arctan2(bx, bz)) if b > 0 else 0.0
        nmx, nmz = 0.5 * (bx / b if b > 0 else 0.0), 0.5 * (bz / b if b > 0 else 1.0)
        if abs(nmx - mx) < 1e-16 and abs(nmz - mz) < 1e-16:
            mx, mz = nmx, nmz
            break
        mx, mz = nmx, nmz
    e = -J * mx * mx - h * mz
    return {"e": e, "mx": mx, "mz": mz, "iters": it, "N": N, "mode": "stream"}


# --------------------------------------------------------------------------- #
#  ORACLE reference: exact e0_per_spin(N) of the j=N/2 collective block         #
# --------------------------------------------------------------------------- #
def e0_eigh(N, J=1.0, h=0.5):
    """oracle.py's own tool: lowest eigenvalue / N via scipy eigh_tridiagonal.
    O(N) memory; LAPACK stebz int32-overflows near N~5.4e8 (cross-check only)."""
    j = N / 2.0
    m = np.arange(-j, j + 1)
    diag = -(J / N) * m ** 2
    mm = m[:-1]
    off = -(h / 2.0) * np.sqrt(j * (j + 1) - mm * (mm + 1))
    w = eigh_tridiagonal(diag, off, select="i", select_range=(0, 0))[0]
    return w[0] / N


if HAVE_NUMBA:
    @numba.njit(cache=True, fastmath=False)
    def _sturm_below(N, J, h, lam):
        """# eigenvalues < lam of the (N+1)-dim j=N/2 collective tridiagonal block,
        matrix-free.  d_k=-(J/N)m^2 (m=-j..j), e_{k-1}^2=(h/2)^2 (j(j+1)-m'(m'+1)),
        m'=m_{k-1}.  Sturm recurrence q_k=(d_k-lam)-e_{k-1}^2/q_{k-1}; count q_k<0."""
        j = 0.5 * N
        jj1 = j * (j + 1.0)
        hh4 = 0.25 * h * h
        JN = J / N
        m_prev = -j
        q = (-JN * m_prev * m_prev) - lam
        cnt = 1 if q < 0.0 else 0
        for k in range(1, N + 1):
            e2 = hh4 * (jj1 - m_prev * (m_prev + 1.0))
            m = -j + k
            q = (-JN * m * m - lam) - e2 / q
            if q < 0.0:
                cnt += 1
            m_prev = m
        return cnt


def e0_sturm(N, J=1.0, h=0.5, e_abstol=1e-15, log_every=None):
    """Lowest eigenvalue / N by matrix-free Sturm bisection.  O(N) time, O(1) memory.
    e_abstol is the target absolute tolerance on e0=lambda/N."""
    lo = -0.6 * N          # lambda_0 ~ -0.3125 N is safely inside (-0.6N, 0)
    hi = 0.0
    abstol = e_abstol * N
    step = 0
    while hi - lo > abstol:
        mid = 0.5 * (lo + hi)
        if _sturm_below(N, J, h, mid) >= 1:
            hi = mid
        else:
            lo = mid
        step += 1
        if log_every and step % log_every == 0:
            print(f"    [sturm] step {step:2d}  e0 in [{lo / N:.15f}, {hi / N:.15f}]", flush=True)
    return 0.5 * (lo + hi) / N


# --------------------------------------------------------------------------- #
#  driver                                                                      #
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--N", type=int, required=True)
    ap.add_argument("--J", type=float, default=1.0)
    ap.add_argument("--h", type=float, default=0.5)
    ap.add_argument("--explicit", action="store_true", help="also run the explicit N-spin real-space Weiss SCF (stores N float32 angles)")
    ap.add_argument("--explicit-stream", action="store_true", help="explicit N-spin Weiss SCF, streamed (O(chunk) memory, reaches any N)")
    ap.add_argument("--explicit-chunk", type=int, default=100_000_000)
    ap.add_argument("--cross-check", action="store_true", help="also compute eigh_tridiagonal (N<=5e8) to verify the Sturm reference")
    ap.add_argument("--out", type=str, default=None)
    args = ap.parse_args()
    N, J, h = args.N, args.J, args.h

    t_all = time.time()
    print(f"[lmg--mf] N={N:,} J={J} h={h}  ({'broken' if h < J else 'symmetric'} phase)", flush=True)

    # 1) METHOD: mean field (size-independent, single-site Weiss SCF)
    mf = mean_field_single(J, h)
    e_mf = mf["e"]
    print(f"[mf] single-site Weiss SCF: e_MF={e_mf:.15f}  m_x={mf['mx']:.15f}  m_z={mf['mz']:.15f}"
          f"  seed={mf['seed']} iters={mf['iters']}", flush=True)

    # 1b) optional: explicit real-space Weiss SCF over N spins (method genuinely at N)
    mfx = None
    if args.explicit or args.explicit_stream:
        t = time.time()
        if args.explicit_stream:
            mfx = mean_field_explicit_stream(N, J, h, chunk=args.explicit_chunk)
        else:
            mfx = mean_field_explicit(N, J, h, chunk=args.explicit_chunk)
        print(f"[mf] explicit real-space SCF ({mfx['mode']}) over {N:,} spins: e_MF={mfx['e']:.15f}"
              f"  m_x={mfx['mx']:.12f} m_z={mfx['mz']:.12f} iters={mfx['iters']}"
              f"  ({time.time()-t:.1f}s)", flush=True)

    # incremental manifest write (MF part) so a wall-timeout during the long Sturm
    # reference still leaves the mean-field result on disk (CLAUDE.md per-cell writes)
    def _write(partial):
        if not args.out:
            return
        with open(args.out, "w") as f:
            json.dump(partial, f, indent=2)
    base = {
        "cell": "lmg--mf", "N": N, "J": J, "h": h, "phase": "broken" if h < J else "symmetric",
        "method": "mean field (Weiss self-consistent field)",
        "e_mf": e_mf, "mx_mf": mf["mx"], "mz_mf": mf["mz"], "mf_seed": mf["seed"], "mf_iters": mf["iters"],
        "explicit_scf": mfx, "e0_oracle": None, "rel_err_e0": None, "status_partial": "mf_done_sturm_pending",
        "host": platform.node(), "python": sys.version.split()[0], "numpy": np.__version__,
    }
    _write(base)

    # 2) ORACLE reference: exact e0_per_spin(N)
    t = time.time()
    if not HAVE_NUMBA:
        raise RuntimeError("numba required for the Sturm reference")
    _ = e0_sturm(1000, J, h)                              # warm up the JIT (excluded from timing)
    t = time.time()
    e0 = e0_sturm(N, J, h, log_every=10)
    t_sturm = time.time() - t
    print(f"[ref] Sturm e0_per_spin({N:,}) = {e0:.15f}   ({t_sturm:.1f}s)", flush=True)

    xcheck = None
    if args.cross_check:
        if N <= 500_000_000:
            eh = e0_eigh(N, J, h)
            xcheck = {"e0_eigh": eh, "abs_diff_sturm_vs_eigh": abs(eh - e0)}
            print(f"[ref] eigh_tridiagonal cross-check: e0={eh:.15f}  |sturm-eigh|={abs(eh-e0):.2e}", flush=True)
        else:
            print(f"[ref] cross-check skipped (N>5e8 exceeds int32 stebz wall)", flush=True)

    # 3) benchmark numbers
    rel_err = abs(e_mf - e0) / abs(e0)
    sx_oracle = 0.5 * np.sqrt(1.0 - (h / J) ** 2) if h < J else 0.0
    rel_err_mx = abs(mf["mx"] - sx_oracle) / abs(sx_oracle) if sx_oracle else 0.0
    # precision cross-check at the frontier (eigh cannot run past ~5.4e8): the exact
    # finite-N energy obeys e0_per_spin = -0.3125 - 0.0669873/N + O(1/N^2)
    e0_fit = -(J / 4.0 + h * h / (4.0 * J)) - 0.0669873 / N
    fit_dev = abs(e0 - e0_fit)
    print(f"[bench] e0:   MF={e_mf:.15f}  oracle={e0:.15f}  rel_err={rel_err:.6e}", flush=True)
    print(f"[bench] <Sx>/N (order param):  MF={mf['mx']:.15f}  oracle={sx_oracle:.15f}  rel_err={rel_err_mx:.3e}", flush=True)
    print(f"[bench] precision: |e0_sturm - fit(-0.3125-0.0669873/N)| = {fit_dev:.2e}  (must be << |corr|={abs(e0+0.3125):.2e})", flush=True)

    manifest = dict(base)
    manifest.update({
        "e0_oracle": e0, "oracle_source": "exact j=N/2 collective-block lowest eigenvalue (matrix-free Sturm bisection == oracle.py eigh_tridiagonal)",
        "rel_err_e0": rel_err,
        "sx_order_mf": mf["mx"], "sx_order_oracle": sx_oracle, "rel_err_sx_order": rel_err_mx,
        "e0_fit_check": e0_fit, "e0_fit_deviation": fit_dev,
        "sturm_seconds": t_sturm, "wall_seconds": time.time() - t_all,
        "cross_check": xcheck, "status_partial": "complete",
    })
    if args.out:
        with open(args.out, "w") as f:
            json.dump(manifest, f, indent=2)
        print(f"[out] wrote {args.out}", flush=True)
    print(f"[done] wall={manifest['wall_seconds']:.1f}s", flush=True)


if __name__ == "__main__":
    main()
