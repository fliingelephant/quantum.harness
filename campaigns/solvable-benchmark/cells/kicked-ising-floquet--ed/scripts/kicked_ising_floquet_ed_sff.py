#!/usr/bin/env python3
"""Self-dual kicked-Ising Floquet SFF by matrix-free exact diagonalization.

Observable (ORACLE.md headline): the disorder-averaged spectral form factor

    K(t) = < | tr U_F^t[h] |^2 >_h ,
    U_F  = e^{-i b Sum_j sigma^x_j} e^{-i (J Sum_j sigma^z_j sigma^z_{j+1} + Sum_j h_j sigma^z_j)},

self-dual point J = b = pi/4, PBC, h_j ~ U(-pi,pi) i.i.d.  Bertini-Kos-Prosen
(PRL 121, 264101) give the thermodynamic-limit odd-t ramp  K(t) -> 2t-1 (t<=5).

METHOD: EXACT DIAGONALIZATION, matrix-free.  tr U_F^t = Sum_x <x|U_F^t|x> is
evaluated EXACTLY in the 2^L computational basis: each basis column |x> is
propagated forward t Floquet steps and its own component read off, never forming
the dense 2^L x 2^L operator (method-ed SKILL.md: "applies it matrix-free";
"matrix-free ... is the default beyond small blocks").  One Floquet step = the
diagonal Ising+field phase e^{-iE_z} then L single-qubit transverse kicks
e^{-i b sigma^x} -- the SAME operator the oracle diagonalizes densely, applied
matrix-free so memory is O(2^L) (the mandated size lever) not O(4^L).  Work per
realization is O(t * L * 4^L); disorder is Monte-Carlo averaged.  The disorder
breaks translation per realization, so no symmetry block reduces D = 2^L.

Kernel: numba in-place butterfly, parallel over basis states (all cores busy
even for few realizations); realizations looped in Python.  Pure-numpy fallback
if numba is absent (small L only).
"""
import argparse
import json
import os
import sys
import time

import numpy as np
from scipy.linalg import expm

X = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=complex)

try:
    import numba
    from numba import njit, prange, get_num_threads, set_num_threads
    HAVE_NUMBA = True
except Exception:                                          # pragma: no cover
    HAVE_NUMBA = False


if HAVE_NUMBA:
    @njit(parallel=True, fastmath=True, nogil=True)
    def realization_trace(phase, c, s, L, tmax, nthreads):
        """tr U_F^t for t=1..tmax, one disorder realization (phase = e^{-iE_z}).

        Parallel over basis states x: each thread propagates |x> in place and
        records <x|U_F^t|x> after every Floquet step.
        """
        d = 1 << L
        tr = np.zeros((nthreads, tmax + 1), dtype=np.complex128)
        chunk = (d + nthreads - 1) // nthreads
        ims = -1j * s
        for tid in prange(nthreads):
            psi = np.empty(d, dtype=np.complex128)   # per-thread, NUMA-local first-touch
            x0 = tid * chunk
            x1 = min(d, x0 + chunk)
            for x in range(x0, x1):
                for i in range(d):
                    psi[i] = 0.0
                psi[x] = 1.0
                for t in range(1, tmax + 1):
                    for i in range(d):                      # diagonal D
                        psi[i] *= phase[i]
                    for j in range(L):                      # kick K
                        step = 1 << j
                        two = step << 1
                        for base in range(0, d, two):
                            for off in range(base, base + step):
                                a = psi[off]
                                b = psi[off + step]
                                psi[off] = c * a + ims * b
                                psi[off + step] = ims * a + c * b
                    tr[tid, t] += psi[x]                    # <x|U_F^t|x>
        out = np.zeros(tmax + 1, dtype=np.complex128)
        for tid in range(nthreads):
            for t in range(tmax + 1):
                out[t] += tr[tid, t]
        return out


def realization_trace_numpy(phase, c, s, L, tmax):
    """Pure-numpy reference (small L)."""
    d = 1 << L
    k = np.array([[c, -1j * s], [-1j * s, c]], dtype=complex)
    tr = np.zeros(tmax + 1, dtype=complex)
    B = 64
    for b0 in range(0, d, B):
        w = min(B, d - b0)
        C = np.zeros((d, w), dtype=complex)
        cols = np.arange(b0, b0 + w)
        C[cols, np.arange(w)] = 1.0
        for t in range(1, tmax + 1):
            C *= phase[:, None]
            for j in range(L):
                v = C.reshape(1 << (L - 1 - j), 2, 1 << j, w)
                a0 = v[:, 0].copy()
                a1 = v[:, 1].copy()
                v[:, 0] = k[0, 0] * a0 + k[0, 1] * a1
                v[:, 1] = k[1, 0] * a0 + k[1, 1] * a1
                C = v.reshape(d, w)
            tr[t] += C[cols, np.arange(w)].sum()
    return tr


def build_diag_phase(L, J, b, h):
    """e^{-i E_z},  E_z = J Sum_j s_j s_{j+1} + Sum_j h_j s_j,  s_j = 1-2 bit_j."""
    d = 1 << L
    bits = (np.arange(d, dtype=np.int64)[:, None] >> np.arange(L, dtype=np.int64)[None, :]) & 1
    s = (1 - 2 * bits).astype(np.float64)
    zz = np.sum(s * np.roll(s, -1, axis=1), axis=1)
    Ez = J * zz + s @ h
    return np.exp(-1j * Ez)


def h_for(seed, r, L):
    child = np.random.SeedSequence(seed).spawn(r + 1)[r]
    return np.random.default_rng(child).uniform(-np.pi, np.pi, L)


def compute_sff(L, J, b, nreal, tmax, seed, nthreads, progress_every, log=sys.stdout):
    c, s = float(np.cos(b)), float(np.sin(b))
    if HAVE_NUMBA:
        set_num_threads(nthreads)
        nt = get_num_threads()
    per = np.zeros((nreal, tmax + 1))
    t0 = time.time()
    for r in range(nreal):
        phase = build_diag_phase(L, J, b, h_for(seed, r, L))
        if HAVE_NUMBA:
            tr = realization_trace(phase, c, s, L, tmax, nt)
        else:
            tr = realization_trace_numpy(phase, c, s, L, tmax)
        per[r] = np.abs(tr) ** 2
        done = r + 1
        if done % progress_every == 0 or done == nreal:
            m = per[:done].mean(0)
            dt = time.time() - t0
            msg = "  [%6.1fs] real %d/%d  (%.1fs/real)  " % (dt, done, nreal, dt / done)
            msg += "  ".join("K(%d)=%.3f" % (t, m[t]) for t in range(1, tmax + 1))
            print(msg, file=log, flush=True)
    mean = per.mean(0)
    subs = np.array_split(per, 4)
    band = np.array([sub.mean(0) for sub in subs]).std(0)
    return mean, band, per


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--L", type=int, required=True)
    ap.add_argument("--nreal", type=int, default=48)
    ap.add_argument("--tmax", type=int, default=5)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--b", type=str, default="pi/4", help="'pi/4' self-dual, 'pi/5' control")
    ap.add_argument("--J", type=str, default="pi/4")
    ap.add_argument("--nthreads", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", os.cpu_count())))
    ap.add_argument("--progress-every", type=int, default=0)
    ap.add_argument("--out", type=str, default="")
    ap.add_argument("--label", type=str, default="")
    args = ap.parse_args()

    def ang(x):
        return np.pi / float(x.split("/")[1]) if x.startswith("pi/") else float(x)

    J, b = ang(args.J), ang(args.b)
    prog = args.progress_every or max(1, args.nreal // 20)

    print("kicked-ising-floquet ED SFF (matrix-free trace, numba=%s)" % HAVE_NUMBA, flush=True)
    print("L=%d nreal=%d tmax=%d seed=%d J=%.6f b=%.6f nthreads=%d"
          % (args.L, args.nreal, args.tmax, args.seed, J, b, args.nthreads), flush=True)
    t0 = time.time()
    mean, band, per = compute_sff(args.L, J, b, args.nreal, args.tmax, args.seed,
                                  args.nthreads, prog)
    wall = time.time() - t0

    bkp = {t: (2 * t - 1) for t in range(1, args.tmax + 1)}
    result = {
        "label": args.label, "model": "kicked-ising-floquet",
        "method": "ed-matrix-free-trace", "software": "python+numba",
        "L": args.L, "nreal": args.nreal, "tmax": args.tmax, "seed": args.seed,
        "J": J, "b": b, "nthreads": args.nthreads, "wall_s": wall,
        "core_s": wall * args.nthreads, "core_h": wall * args.nthreads / 3600.0,
        "sff_mean": {str(t): float(mean[t]) for t in range(1, args.tmax + 1)},
        "sff_band": {str(t): float(band[t]) for t in range(1, args.tmax + 1)},
        "bkp_tl": {str(t): bkp[t] for t in range(1, args.tmax + 1)},
        "rel_err_vs_bkp": {str(t): float(abs(mean[t] - bkp[t]) / bkp[t]) for t in range(1, args.tmax + 1)},
        "status": "ok",
    }
    print("\nRESULT L=%d b=%.5f nreal=%d wall=%.1fs core_h=%.2f"
          % (args.L, b, args.nreal, wall, result["core_h"]), flush=True)
    for t in range(1, args.tmax + 1):
        print("  K(%d) = %.4f +- %.4f   (BKP 2t-1 = %d, rel_err=%.3f)"
              % (t, mean[t], band[t], bkp[t], result["rel_err_vs_bkp"][str(t)]), flush=True)
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(result, f, indent=2)
        print("wrote", args.out, flush=True)


if __name__ == "__main__":
    main()
