#!/usr/bin/env python3
"""LMG x ED benchmark -- collective-block exact diagonalization (custom NumPy/SciPy/numba).

Card-legal size lever (method-ed: "everything scales with D, the symmetry-reduced
block -- never the site count N alone").  The LMG Hamiltonian

    H = -(J/N) S_x^2 - h S_z ,   S_a = (1/2) sum_i sigma^a_i  (TOTAL/collective spin)

is built entirely from components of the total spin, so [S^2, H] = 0 and the
ground state lives in the maximal-spin sector j = N/2 (dim N+1) -- an EXACT
2^N -> (N+1) collapse (LMG oracle card, T6).  Neither sanctioned ED tool exposes
this SU(2)/collective block (method-ed feature matrix: XDiag "no SU(2)", QuSpin
no SU(2)), so a custom NumPy/SciPy build is the sanctioned route (method-ed
"Select software" custom-build clause -- the same R4 deviation toric-code--ed
recorded for its local-Z2 stabilizer sectors).  D = N+1 is LINEAR in N, so ED is
O(N)-bound, NOT Hilbert-space-bound.

VALUE = z-basis |j,m> build (S_z diagonal), INDEPENDENT of the oracle's x-basis
(S_x diagonal).  In the z-basis S_x^2 couples m -> m, m+-2, so even/odd m DECOUPLE
into two tridiagonal parity (Z_2 spin-flip) blocks (an extra size lever).
REFERENCE (oracle) = the oracle's own x-basis matrix collective_block(N,J,h),
solved for its lowest eigenvalue by the SAME routine -- so rel_err is a genuine
z-basis vs x-basis cross-check of the exact answer.

SOLVER: scipy's LP64 stebz (eigvalsh_tridiagonal) overflows int32 in its 4*n
workspace at n > ~5.37e8 (the method-ed ">2e9 index" pitfall; same overflow class
as toric-code's ARPACK).  Remedy = a numba-jit Sturm-sequence bisection (int64,
identical algorithm to stebz, machine precision, and LEANER: only the (d,e) arrays,
no eigenvector).  --solver stebz stays available for cross-validation at n<5.3e8.

z-basis matrix elements (m = -j..j):
    diag(m) = -(J/N)*(j(j+1)-m^2)/2 - h*m
    off(m)  = <m+2|H|m> = -(J/N)/4 * sqrt(j(j+1)-m(m+1)) * sqrt(j(j+1)-(m+1)(m+2))
Validated to machine precision vs dense ED, sparse Lanczos, scipy stebz, and the
literal oracle at N up to 5e8.

One N per invocation (clean per-N peak RSS); appends one JSON record to --out.
"""
import argparse
import gc
import importlib
import json
import resource
import sys
import time

import numpy as np
from numba import njit

ORACLE_INT32_MAX = 536_000_000     # literal e0_collective (stebz) works below ~5.37e8


def peak_rss_bytes():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024   # Linux KiB


@njit(cache=True, fastmath=False)
def _sturm_count(d, e, sigma, pivmin):
    """Number of eigenvalues < sigma (negative pivots of the Sturm sequence)."""
    n = d.shape[0]
    cnt = 0
    q = d[0] - sigma
    if q < 0.0:
        cnt += 1
    for i in range(1, n):
        if -pivmin < q < pivmin:
            q = -pivmin
        q = (d[i] - sigma) - e[i - 1] * e[i - 1] / q
        if q < 0.0:
            cnt += 1
    return cnt


@njit(cache=True, fastmath=False)
def _lowest_eig_sturm(d, e, nsteps=200):
    """Lowest eigenvalue of a symmetric tridiagonal via Sturm bisection (int64-clean)."""
    n = d.shape[0]
    lo = d[0]; hi = d[0]
    for i in range(n):
        r = 0.0
        if i > 0:
            r += abs(e[i - 1])
        if i < n - 1:
            r += abs(e[i])
        if d[i] - r < lo:
            lo = d[i] - r
        if d[i] + r > hi:
            hi = d[i] + r
    scale = max(abs(lo), abs(hi))
    pivmin = 1e-30 * scale if scale > 0.0 else 1e-300
    eps = 2.220446049250313e-16
    for _ in range(nsteps):
        mid = 0.5 * (lo + hi)
        if mid <= lo or mid >= hi:
            break
        if _sturm_count(d, e, mid, pivmin) >= 1:
            hi = mid
        else:
            lo = mid
        if (hi - lo) <= 4.0 * eps * max(1.0, abs(hi)):
            break
    return 0.5 * (lo + hi)


def zbasis_parity_de(N, J, h, offset):
    """(d, e) of one z-basis parity block: m = -j+offset, -j+offset+2, ... ."""
    j = N / 2.0
    jj = j * (j + 1.0)
    m = np.arange(-j + offset, j + 0.5, 2.0)
    d = m * m
    d -= jj
    d *= (J / N) / 2.0
    d -= h * m
    ml = m[:-1]
    a = jj - ml * (ml + 1.0)
    np.sqrt(a, out=a)
    b = jj - (ml + 1.0) * (ml + 2.0)
    np.sqrt(b, out=b)
    a *= b
    a *= -(J / N) / 4.0
    del b, m
    gc.collect()
    return np.ascontiguousarray(d), np.ascontiguousarray(a)


def lowest_block(d, e, solver):
    if solver == "sturm":
        return float(_lowest_eig_sturm(d, e))
    from scipy.linalg import eigvalsh_tridiagonal
    return float(eigvalsh_tridiagonal(d, e, select="i", select_range=(0, 0),
                                      lapack_driver="stebz", check_finite=False)[0])


def solve_mine(N, J, h, solver):
    """Ground energy E0 (total) from the two z-basis parity blocks."""
    d, e = zbasis_parity_de(N, J, h, 0)
    e_even = lowest_block(d, e, solver)
    del d, e; gc.collect()
    d, e = zbasis_parity_de(N, J, h, 1)
    e_odd = lowest_block(d, e, solver)
    del d, e; gc.collect()
    return (e_even, "even") if e_even <= e_odd else (e_odd, "odd")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--N", type=int, required=True)
    ap.add_argument("--J", type=float, default=1.0)
    ap.add_argument("--h", type=float, default=0.5)
    ap.add_argument("--oracle-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--solver", choices=["sturm", "stebz"], default="sturm")
    args = ap.parse_args()
    N, J, h = args.N, args.J, args.h

    sys.path.insert(0, args.oracle_dir)
    orc = importlib.import_module("lmg.oracle")

    print(f"[N={N:,} J={J} h={h} solver={args.solver}] start", flush=True)

    # --- VALUE: z-basis parity-block ED
    t0 = time.time()
    E0_mine, lower = solve_mine(N, J, h, args.solver)
    e0_mine = E0_mine / N
    t_mine = time.time() - t0
    print(f"[N={N:,}] mine (z-basis, {lower}): e0/spin={e0_mine:.15f}  ({t_mine:.2f}s)",
          flush=True)
    gc.collect()

    # --- REFERENCE: the oracle's own x-basis matrix, solved by the same 64-bit routine
    t1 = time.time()
    dx, ex = orc.collective_block(N, J, h)      # oracle x-basis (S_x diag) tridiagonal
    e0_oracle = float(lowest_block(np.ascontiguousarray(dx),
                                   np.ascontiguousarray(ex), args.solver)) / N
    del dx, ex; gc.collect()
    t_oracle = time.time() - t1
    e0_thermo = float(orc.e0_thermo(J, h))
    abs_err = abs(e0_mine - e0_oracle)
    rel_err = abs_err / abs(e0_oracle)
    print(f"[N={N:,}] oracle-xbasis: e0/spin={e0_oracle:.15f}  ({t_oracle:.2f}s)  "
          f"rel_err={rel_err:.3e}  dev_thermo={e0_mine - e0_thermo:.3e}", flush=True)

    # --- loop closure: literal oracle (stebz) where it does not overflow int32
    e0_literal = None
    rel_err_literal = None
    if N <= ORACLE_INT32_MAX:
        e0_literal = float(orc.e0_collective(N, J, h))
        rel_err_literal = abs(e0_mine - e0_literal) / abs(e0_literal)
        print(f"[N={N:,}] literal oracle (stebz): e0/spin={e0_literal:.15f}  "
              f"rel_err={rel_err_literal:.3e}  (numba-Sturm reproduces stebz oracle)",
              flush=True)

    rec = {
        "N": N, "J": J, "h": h, "solver": args.solver,
        "observable": "e0_per_spin",
        "value": e0_mine,
        "oracle": e0_oracle,
        "oracle_source": "x-basis collective_block, 64-bit Sturm"
                         if args.solver == "sturm" else "x-basis collective_block, stebz",
        "abs_err": abs_err,
        "rel_err": rel_err,
        "oracle_literal": e0_literal,
        "rel_err_vs_literal": rel_err_literal,
        "e0_thermodynamic": e0_thermo,
        "dev_from_thermo": e0_mine - e0_thermo,
        "lower_parity": lower,
        "wall_mine_s": t_mine,
        "wall_oracle_s": t_oracle,
        "peak_rss_bytes": peak_rss_bytes(),
        "peak_rss_gb": peak_rss_bytes() / 2**30,
        "software": f"custom z-basis collective-block ED; numpy {np.__version__}; "
                    f"solver={args.solver} (numba Sturm bisection / scipy stebz)",
    }
    with open(args.out, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"[N={N:,}] done -> {args.out}  peak_rss={rec['peak_rss_gb']:.2f} GB", flush=True)


if __name__ == "__main__":
    main()
