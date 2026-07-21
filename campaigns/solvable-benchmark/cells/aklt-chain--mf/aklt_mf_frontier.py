#!/usr/bin/env python3
"""AKLT chain x MF -- explicit real-space Weiss SCF, vectorised + chunked for large L.

Genuinely instantiates an L-site chain (every site's spin-1 state stored and
updated each SCF sweep) and relaxes it by the molecular-field loop:
    h_i = <phi_{i-1}|H2|.>_{i-1} + <phi_{i+1}|H2|.>_{i+1}  (3x3 Hermitian),
    phi_i <- ground state of h_i,   H2 = S.S + (1/3)(S.S)^2  (oracle operator).
Peak memory ~ 2 state buffers (2 * 3 * itemsize bytes/site) + O(chunk); the
(L,3,3) field/eigh work is streamed in chunks so L is memory-lean.

The converged energy is the campaign-frozen closed form e/site = -1/3 (global
product-state minimum, Neel); this driver measures implementation reach at scale.
Progress (per sweep: iter, e/site, max-change) is flushed for live monitoring.
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
import numpy as np

_s2 = np.sqrt(2.0)
SP = np.array([[0, _s2, 0], [0, 0, _s2], [0, 0, 0]], complex)
SM = SP.conj().T
SX = 0.5 * (SP + SM)
SY = 0.5j * (SM - SP)
SZ = np.diag([1.0, 0.0, -1.0]).astype(complex)
SVEC = [SX, SY, SZ]
SS = sum(np.kron(Sa, Sa) for Sa in SVEC)
H2 = (SS + (1.0 / 3.0) * (SS @ SS)).reshape(3, 3, 3, 3)  # (a_i, b_j, c_i, d_j)


def peak_rss_gb():
    import resource
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return r / (1024**3) if sys.platform == "darwin" else r / (1024**2)


def field_kernel(phi_block, H2c):
    """h_kernel[l,a,c] = sum_bd conj(phi[l,b]) H2[a,b,c,d] phi[l,d] for a block of sites."""
    return np.einsum('lb,abcd,ld->lac', phi_block.conj(), H2c, phi_block, optimize=True)


def batched_ground(h):
    """Lowest eigenvector of each 3x3 Hermitian h[l] -> (n,3)."""
    w, v = np.linalg.eigh(h)          # ascending eigenvalues
    return v[:, :, 0]                 # column 0 = lowest


def run(L, dtype, chunk, seed, maxit, tol, mix, progress_every, threads):
    t0 = time.time()
    ci = np.dtype(dtype)
    H2c = H2.astype(ci)
    H2d = H2.astype(np.complex128)
    psi = np.empty((L, 3), ci)
    if seed == "neel":
        psi[0::2] = np.array([1, 0, 0], ci)
        psi[1::2] = np.array([0, 0, 1], ci)
    else:
        rng = np.random.default_rng(1)
        v = (rng.standard_normal((L, 3)) + 1j * rng.standard_normal((L, 3))).astype(ci)
        psi = v / np.linalg.norm(v, axis=1, keepdims=True)
    psi_new = np.empty_like(psi)
    bounds = list(range(0, L, chunk))
    pool = ThreadPoolExecutor(max_workers=threads) if threads > 1 else None
    print(f"setup L={L} dtype={dtype} chunk={chunk} threads={threads} seed={seed} "
          f"n_chunks={len(bounds)} state_bytes/site={2*3*ci.itemsize} "
          f"peak_after_alloc_GB={peak_rss_gb():.2f}", flush=True)

    def sweep_chunk(lo):
        hi = min(lo + chunk, L)
        idx = np.arange(lo, hi)
        h = field_kernel(psi[(idx - 1) % L], H2c) + field_kernel(psi[(idx + 1) % L], H2c)
        g = batched_ground(h).astype(ci)
        old = psi[lo:hi]
        ph = np.exp(-1j * np.angle(np.sum(old.conj() * g, axis=1) + 1e-30))
        g = g * ph[:, None]
        mixed = (1 - mix) * old + mix * g
        psi_new[lo:hi] = mixed / np.linalg.norm(mixed, axis=1, keepdims=True)

    def energy_chunk(lo):
        hi = min(lo + chunk, L)
        # states stay complex64 in memory; upcast the per-chunk reduction to
        # complex128 so the summed bond energy is float64-accurate (float32
        # accumulation over ~1e6 terms would otherwise add ~1e-5 noise).
        a = psi[lo:hi].astype(np.complex128)
        b = psi[(np.arange(lo, hi) + 1) % L].astype(np.complex128)
        return float(np.real(np.einsum('lb,ld,abcd,la,lc->', b.conj(), b, H2d,
                                       a.conj(), a, optimize=True)))

    def dispatch(fn):
        if pool is None:
            return [fn(lo) for lo in bounds]
        return list(pool.map(fn, bounds))

    e_old = np.inf
    e = np.nan
    for it in range(1, maxit + 1):
        dispatch(sweep_chunk)                       # SCF sweep (chunks -> threads)
        dmax = float(np.max(np.abs(psi_new - psi)))
        psi, psi_new = psi_new, psi
        e = sum(dispatch(energy_chunk)) / L         # energy per site
        if it % progress_every == 0 or it == 1:
            print(f"progress iter={it} e_per_site={e:.12f} max_change={dmax:.3e} "
                  f"peak_GB={peak_rss_gb():.2f} t={time.time()-t0:.1f}s", flush=True)
        if abs(e - e_old) < tol and dmax < 1e-9:
            break
        e_old = e
    if pool is not None:
        pool.shutdown()

    wall = time.time() - t0
    e_oracle = -2.0 / 3.0
    out = {
        "L": L, "dtype": dtype, "chunk": chunk, "seed": seed,
        "e_per_site": e, "e_oracle": e_oracle,
        "rel_err": abs(e - e_oracle) / abs(e_oracle),
        "n_iter": it, "wall_s": wall, "peak_rss_gb": peak_rss_gb(),
    }
    print("RESULT " + json.dumps(out), flush=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--L", type=int, required=True)
    ap.add_argument("--dtype", default="complex64", choices=["complex64", "complex128"])
    ap.add_argument("--chunk", type=int, default=4_000_000)
    ap.add_argument("--seed", default="neel", choices=["neel", "random"])
    ap.add_argument("--maxit", type=int, default=100)
    ap.add_argument("--tol", type=float, default=1e-12)
    ap.add_argument("--mix", type=float, default=1.0)
    ap.add_argument("--progress-every", type=int, default=1)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    res = run(a.L, a.dtype, a.chunk, a.seed, a.maxit, a.tol, a.mix, a.progress_every,
              a.threads)
    if a.out:
        with open(a.out, "w") as f:
            json.dump(res, f, indent=2)
