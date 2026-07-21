#!/usr/bin/env python3
"""Self-dual kicked-Ising Floquet spectral form factor via quantum-circuit simulation.

Model (PBC, L qubits):
    U_F = e^{-i H_K} e^{-i H_I},  H_I = J Σ_j σ^z_j σ^z_{j+1} + Σ_j h_j σ^z_j,  H_K = b Σ_j σ^x_j
    self-dual point  J = b = π/4 ;  h_j ~ U(-π, π)  quenched longitudinal disorder.

Observable — disorder-averaged spectral form factor (Bertini-Kos-Prosen 2018, Eq. 6):
    K(t) = < |tr U_F^t|^2 >_h ,   BKP exact odd-t ramp:  K(t) -> 2t-1  (t<=5),  2t  (t>=7).

Method — QCS (TensorCircuit-NG / JAX).  The self-dual point makes U_F a depth-t, 1D
brickwork circuit, so tr U_F^t contracts EXACTLY in the space direction through a
transfer matrix whose dimension is 2^t (set by the Floquet time t, INDEPENDENT of L).
This is the space-time-duality "exact-structure shortcut": a shallow-in-time circuit is
contractible at arbitrary width L.

    tr U_F^t = Tr[ Π_{j=1}^{L} T(h_j) ] ,   T(h)[w,w'] = A(w) e^{-i h M(w)} e^{-i J C(w,w')}
      worldline w ∈ {0,1}^t (2^t configs) ;  s(b)=1-2b ;
      A(w)=Π_τ k[w_τ, w_{τ+1 mod t}]  (kick weight, k=e^{-i b σ^x}) ;
      M(w)=Σ_τ s(w_τ) ;  C(w,w')=Σ_τ s(w_τ) s(w'_τ).

Two computations:
  * route-A (GENUINE simulation, cost ∝ nreal·L): per-realization tr U_F^t via a
    JAX-compiled scan over the L site transfer matrices, log-rescaled for stability,
    Monte-Carlo averaged over `nreal` disorder realizations.  This is the frontier
    (larger L costs proportionally more core-hours).
  * EXACT reference (cost O(1) in L): the disorder average factorizes over sites, so
    K(t) = Tr[ 𝕋^L ],  𝕋 = <T(h) ⊗ T*(h)>_h  (dim 2^{2t}).  The h-average imposes
    M(w)=M(u) exactly (∫_{-π}^{π} e^{-ihΔ}dh/2π = δ_{Δ,0}), the BKP gap-opening step.
    Gives the noiseless K(t) at any L; used as the oracle proxy where oracle.py cannot run.
"""
import argparse, json, os, sys, time
from functools import partial
import numpy as np
from scipy.linalg import expm

X = np.array([[0, 1], [1, 0]], complex)
Z = np.array([[1, 0], [0, -1]], complex)
J_SD = np.pi / 4          # self-dual Ising coupling
B_SD = np.pi / 4          # self-dual transverse kick


# ---------------------------------------------------------------------------
# transfer-matrix building blocks (single copy, dim 2^t)
# ---------------------------------------------------------------------------
def tm_pieces(t, J=J_SD, b=B_SD):
    """A (kick weight, 2^t), M (worldline magnetization, 2^t int), G[w,w']=e^{-iJ C(w,w')}."""
    k = expm(-1j * b * X)
    d = 2 ** t
    bits = (np.arange(d)[:, None] >> np.arange(t)[None, :]) & 1     # bits[w, tau]
    s = 1 - 2 * bits                                               # spins ±1
    A = np.ones(d, complex)
    for tau in range(t):
        A *= k[bits[:, tau], bits[:, (tau + 1) % t]]              # cyclic kick worldline weight
    M = s.sum(1).astype(np.float64)
    C = s @ s.T
    G = np.exp(-1j * J * C)
    return A.astype(np.complex128), M, G.astype(np.complex128)


# ---------------------------------------------------------------------------
# EXACT disorder-averaged K(t) = Tr[𝕋^L]  (doubled transfer matrix, dim 2^{2t})
# ---------------------------------------------------------------------------
def doubled_T(t, J=J_SD, b=B_SD):
    A, M, G = tm_pieces(t, J, b)
    d = 2 ** t
    delta = (M[:, None] == M[None, :]).astype(complex)             # <e^{-ih(M(w)-M(u))}>_h = δ_{M(w),M(u)}
    pref = (A[:, None] * np.conj(A)[None, :]) * delta              # A(w) A*(u) δ_{M,M}
    T2 = (pref[:, :, None, None]
          * G[:, None, :, None]
          * np.conj(G)[None, :, None, :]).reshape(d * d, d * d)
    return T2


def K_exact(t, L, J=J_SD, b=B_SD):
    """Exact <|tr U_F^t|^2>_h = Tr[𝕋^L] via eigen-decomposition (any L)."""
    ev = np.linalg.eigvals(doubled_T(t, J, b))
    return float(np.sum(ev ** L).real)


# ---------------------------------------------------------------------------
# route-A: per-realization tr U_F^t via JAX-compiled scan over L sites
# ---------------------------------------------------------------------------
def make_scan(t, J=J_SD, b=B_SD, rescale_every=128):
    """Return a jitted fn: (carry0-state, h_chunk[nreal, chunk]) -> updated state.
    State = (carry[nreal,d,d], logscale[nreal]).  h fed as arrays (fast numpy RNG upstream)."""
    import jax, jax.numpy as jnp
    from jax import lax
    A, M, G = tm_pieces(t, J, b)
    d = 2 ** t
    Aj, Mj, Gj = jnp.asarray(A), jnp.asarray(M), jnp.asarray(G)

    @jax.jit
    def scan_chunk(carry, ls, hchunk):
        # hchunk: (nreal, chunk); scan over chunk sites
        def step(state, hj):
            carry, ls, j = state
            lam = Aj[None, :] * jnp.exp(-1j * hj[:, None] * Mj[None, :])   # (nreal, d)
            carry = jnp.einsum('nwx,xy->nwy', carry * lam[:, None, :], Gj)
            def rescale(cl):
                cr, l = cl
                nrm = jnp.max(jnp.abs(cr), axis=(1, 2))
                nrm = jnp.where(nrm == 0, 1.0, nrm)
                return cr / nrm[:, None, None], l + jnp.log(nrm)
            carry, ls = lax.cond((j + 1) % rescale_every == 0, rescale,
                                 lambda cl: cl, (carry, ls))
            return (carry, ls, j + 1), None
        (carry, ls, _), _ = lax.scan(step, (carry, ls, 0), hchunk.T)
        return carry, ls

    return scan_chunk, d


def route_A_batch(t, L, hgen, chunk=65536, rescale_every=128):
    """tr U_F^t for a batch of realizations. `hgen(nsite)->(nreal,nsite)` yields disorder.
    Returns |tr U_F^t|^2 per realization (numpy array, len nreal)."""
    import jax.numpy as jnp
    scan_chunk, d = make_scan(t, rescale_every=rescale_every)
    nreal = hgen(1).shape[0]
    carry = jnp.broadcast_to(jnp.eye(d, dtype=jnp.complex128), (nreal, d, d))
    ls = jnp.zeros(nreal)
    done = 0
    while done < L:
        c = min(chunk, L - done)
        h = jnp.asarray(hgen(c))                     # (nreal, c)
        carry, ls = scan_chunk(carry, ls, h)
        carry.block_until_ready()
        done += c
    tr = jnp.trace(carry, axis1=1, axis2=2) * jnp.exp(ls)
    return np.abs(np.asarray(tr)) ** 2


def _worker(args):
    """One process: compute |tr U_F^t|^2 for realizations [r0,r0+nb) at all t in ts."""
    ts, L, r0, nb, seed, chunk, rescale_every = args
    os.environ["JAX_PLATFORMS"] = "cpu"
    os.environ.setdefault("XLA_FLAGS", "--xla_cpu_multi_thread_eigen=false")
    os.environ["OMP_NUM_THREADS"] = "1"
    out = {}
    for t in ts:
        rng = np.random.default_rng([seed, t, r0])   # independent stream per (t, batch)
        def hgen(nsite, rng=rng, nb=nb):
            return rng.uniform(-np.pi, np.pi, (nb, nsite))
        out[t] = route_A_batch(t, L, hgen, chunk=chunk, rescale_every=rescale_every)
    return r0, out


def run_sff(L, nreal, ts, seed, workers, chunk, rescale_every=128, wave=None, log=print):
    """Genuine route-A Monte-Carlo K(t) with `workers` processes, in waves for progress."""
    from concurrent.futures import ProcessPoolExecutor
    workers = max(1, min(workers, nreal))
    wave = wave or workers                           # realizations per progress wave
    per = {t: [] for t in ts}
    t_start = time.time()
    done_real = 0
    with ProcessPoolExecutor(max_workers=workers) as ex:
        while done_real < nreal:
            w = min(wave, nreal - done_real)
            # split this wave's w realizations across workers
            splits = np.array_split(np.arange(done_real, done_real + w), min(workers, w))
            futs = [ex.submit(_worker, (ts, L, int(s[0]), len(s), seed, chunk, rescale_every))
                    for s in splits if len(s)]
            for f in futs:
                _r0, out = f.result()
                for t in ts:
                    per[t].append(out[t])
            done_real += w
            K = {t: float(np.mean(np.concatenate(per[t]))) for t in ts}
            el = time.time() - t_start
            log(f"[progress] realizations={done_real}/{nreal}  elapsed={el:.1f}s  "
                + "  ".join(f"K{t}={K[t]:.4f}" for t in ts), flush=True)
    K = {t: float(np.mean(np.concatenate(per[t]))) for t in ts}
    Kstd = {t: float(np.std(np.concatenate(per[t]), ddof=1) / np.sqrt(nreal)) for t in ts}
    return K, Kstd, time.time() - t_start


# ---------------------------------------------------------------------------
# self-check: transfer-matrix tr U_F^t  ==  TensorCircuit-NG-built circuit  ==  oracle
# ---------------------------------------------------------------------------
def selfcheck(L=8, ts=(1, 2, 3, 4, 5), nreal=4000, seed=7, log=print):
    """Prove the transfer-matrix contraction equals the actual Floquet circuit's trace
    (built in TensorCircuit-NG) and that exact Tr[𝕋^L] reproduces the oracle SFF."""
    import tensorcircuit as tc
    tc.set_backend("jax")
    tc.set_dtype("complex128")                                    # match transfer-matrix precision
    rng = np.random.default_rng(3)

    def uf_matrix_tc(h, J=J_SD, b=B_SD):
        """Build U_F (2^L x 2^L) as a TensorCircuit-NG circuit and return its dense matrix."""
        zz = expm(-1j * J * np.kron(Z, Z))
        c = tc.Circuit(L)
        for j in range(L):
            c.any(j, (j + 1) % L, unitary=zz)                    # e^{-iJ σz σz} bond
        for j in range(L):
            c.rz(j, theta=2 * h[j])                              # e^{-i h_j σz} = rz(2h_j)
        for j in range(L):
            c.rx(j, theta=2 * b)                                 # e^{-i b σx}   = rx(2b)
        return np.asarray(c.matrix())

    # (1) transfer-matrix tr U_F^t == tc-circuit tr U_F^t, per realization
    max_err = 0.0
    for _ in range(2):
        h = rng.uniform(-np.pi, np.pi, L)
        UF = uf_matrix_tc(h)
        ev = np.linalg.eigvals(UF)
        for t in ts:
            tr_tc = np.sum(ev ** t)                              # tr U_F^t from the tc circuit
            tr_tm = _tr_single(t, L, h)                         # tr U_F^t from the transfer matrix
            max_err = max(max_err, abs(tr_tc - tr_tm))
    log(f"[selfcheck] max |tr_tc - tr_TM| over t,realizations = {max_err:.2e}  (want <1e-9)", flush=True)
    assert max_err < 1e-9, "transfer matrix disagrees with TensorCircuit-NG circuit"

    # (2) exact Tr[𝕋^L] vs oracle-style Monte-Carlo SFF
    Kex = {t: K_exact(t, L) for t in ts}
    Kmc = _oracle_style_mc(L, nreal, ts, seed)
    log(f"[selfcheck] L={L} EXACT Tr[T2^L] K = " + ", ".join(f"{Kex[t]:.4f}" for t in ts), flush=True)
    log(f"[selfcheck] L={L} MC({nreal})      K = " + ", ".join(f"{Kmc[t]:.4f}" for t in ts), flush=True)
    for t in ts:
        assert abs(Kmc[t] - Kex[t]) < 0.15 * max(1.0, Kex[t]) + 3 * (Kex[t] / np.sqrt(nreal) + 0.05), \
            f"MC/exact mismatch at t={t}: {Kmc[t]} vs {Kex[t]}"
    log("[selfcheck] PASS", flush=True)
    return Kex, Kmc


def _tr_single(t, L, h, J=J_SD, b=B_SD):
    """Direct complex tr U_F^t for one realization via the transfer-matrix product (numpy)."""
    A, M, G = tm_pieces(t, J, b)
    Tj = [(A * np.exp(-1j * h[j] * M))[:, None] * G for j in range(L)]
    P = Tj[0]
    for j in range(1, L):
        P = P @ Tj[j]
    return np.trace(P)


def _oracle_style_mc(L, nreal, ts, seed, J=J_SD, b=B_SD):
    """Oracle-faithful SFF: build U_F densely per realization, eigenphases, K(t)=<|Σλ^t|^2>."""
    from scipy.linalg import expm as _expm
    rng = np.random.default_rng(seed)
    d = 2 ** L
    bits = (np.arange(d)[:, None] >> np.arange(L)[None, :]) & 1
    s = 1 - 2 * bits
    zz = np.sum(s * np.roll(s, -1, axis=1), axis=1)
    k = _expm(-1j * b * X)
    K = k
    for _ in range(L - 1):
        K = np.kron(K, k)
    per = {t: np.zeros(nreal) for t in ts}
    for r in range(nreal):
        h = rng.uniform(-np.pi, np.pi, L)
        Ez = J * zz + s @ h
        UF = K * np.exp(-1j * Ez)[None, :]
        E = np.exp(1j * np.angle(np.linalg.eigvals(UF)))
        for t in ts:
            per[t][r] = abs(np.sum(E ** t)) ** 2
    return {t: float(per[t].mean()) for t in ts}


# ---------------------------------------------------------------------------
def run_exact(Ls, ts, out=""):
    """Exact disorder-averaged SFF K(t)=Tr[𝕋^L] (dual-unitary space-time contraction).
    Cost O(2^{6t}) per t, INDEPENDENT of L; the space-time-duality shortcut that reaches
    arbitrary width. Stable via one eigendecomposition of the fixed 2^{2t} operator + μ^L."""
    # cache eigenvalues of 𝕋 per t (computed once)
    eig = {t: np.linalg.eigvals(doubled_T(t)) for t in ts}
    rows = []
    for L in Ls:
        K = {t: float(np.sum(eig[t] ** L).real) for t in ts}
        bkp = {t: (2 * t - 1) for t in ts}                       # BKP odd-t ramp (t<=5)
        rel = {t: abs(K[t] - bkp[t]) / bkp[t] for t in ts if t % 2 == 1}
        rows.append({"L": L, "K_exact": K, "bkp_2t_minus_1": bkp,
                     "rel_err_odd_t_vs_bkp": rel})
        print(f"[exact] L={L:>13}: " + ", ".join(f"K{t}={K[t]:.6f}" for t in ts)
              + "  | odd-t rel_err vs 2t-1: " + ", ".join(f"t{t}={rel[t]:.2e}" for t in rel),
              flush=True)
    if out:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        json.dump({"method": "exact Tr[T2^L] (dual-unitary space-time contraction)",
                   "point": "self-dual J=b=pi/4", "ts": ts, "rows": rows}, open(out, "w"), indent=2)
        print(f"[exact] wrote {out}", flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    sc = sub.add_parser("selfcheck")
    sc.add_argument("--L", type=int, default=8)
    sc.add_argument("--nreal", type=int, default=4000)
    sc.add_argument("--seed", type=int, default=7)

    ex = sub.add_parser("exact")
    ex.add_argument("--Ls", type=int, nargs="+", required=True)
    ex.add_argument("--ts", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ex.add_argument("--out", type=str, default="")

    rn = sub.add_parser("run")
    rn.add_argument("--L", type=int, required=True)
    rn.add_argument("--nreal", type=int, required=True)
    rn.add_argument("--ts", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    rn.add_argument("--seed", type=int, default=7)
    rn.add_argument("--workers", type=int, default=os.cpu_count())
    rn.add_argument("--chunk", type=int, default=65536)
    rn.add_argument("--wave", type=int, default=0)
    rn.add_argument("--out", type=str, default="")

    args = ap.parse_args()
    if args.cmd == "selfcheck":
        selfcheck(args.L, nreal=args.nreal, seed=args.seed)
        return
    if args.cmd == "exact":
        run_exact(args.Ls, args.ts, out=args.out)
        return

    ts = args.ts
    print(f"[run] L={args.L} nreal={args.nreal} ts={ts} seed={args.seed} "
          f"workers={args.workers} chunk={args.chunk}", flush=True)
    Kex = {t: K_exact(t, args.L) for t in ts}
    print("[run] exact Tr[T2^L] reference: " + ", ".join(f"K{t}={Kex[t]:.6f}" for t in ts), flush=True)
    K, Kstd, wall = run_sff(args.L, args.nreal, ts, args.seed,
                            args.workers, args.chunk, wave=args.wave or None)
    result = {
        "model": "kicked-ising-floquet", "point": "self-dual J=b=pi/4",
        "L": args.L, "nreal": args.nreal, "seed": args.seed, "ts": ts,
        "workers": args.workers, "chunk": args.chunk, "wall_s": wall,
        "observable": "sff_selfdual  K(t)=<|tr U_F^t|^2>_h",
        "K_mc": {str(t): K[t] for t in ts},
        "K_mc_stderr": {str(t): Kstd[t] for t in ts},
        "K_exact_TrT2L": {str(t): Kex[t] for t in ts},
        "K_bkp_2t_minus_1": {str(t): (2 * t - 1) for t in ts},
        "rel_err_vs_exact": {str(t): abs(K[t] - Kex[t]) / max(abs(Kex[t]), 1e-12) for t in ts},
    }
    print("[run] DONE " + ", ".join(
        f"K{t}={K[t]:.4f}±{Kstd[t]:.4f} (exact {Kex[t]:.4f})" for t in ts), flush=True)
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w") as fh:
            json.dump(result, fh, indent=2)
        print(f"[run] wrote {args.out}", flush=True)
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
