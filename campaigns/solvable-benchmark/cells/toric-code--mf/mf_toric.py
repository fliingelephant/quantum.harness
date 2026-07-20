"""Mean-field (variational product-state / Weiss self-consistent-field) solver
for the toric code  H = -sum_v A_v - sum_p B_p  on an LxL square-lattice torus.

Qubits live on the 2L^2 edges. Star A_v = prod sigma^x over the 4 edges at a
vertex; plaquette B_p = prod sigma^z over the 4 edges of a face. Convention is
byte-for-byte the oracle's (.knowledge/solvable/toric-code/oracle.py):
    edge_index(x,y,d) = 2*((y%L)*L + (x%L)) + d,  d=0 horizontal(+x), d=1 vertical(+y).

Mean field = product-state ansatz  |psi> = prod_i |n_i>,  n_i on the Bloch
sphere.  Only sigma^x and sigma^z enter (A_v, B_p), so the optimum lies in the
x-z plane; parametrise each edge by (x_i, z_i) = (<sigma^x_i>, <sigma^z_i>),
x_i^2 + z_i^2 <= 1 (=1 for a pure state).  Because the state factorises,

    E = -sum_v prod_{i in v} x_i  -  sum_p prod_{i in p} z_i ,   e0 = E / (2L^2).

Self-consistent field: each spin aligns with its molecular field
    b^x_i = sum_{v ni i} prod_{j in v, j!=i} x_j ,
    b^z_i = sum_{p ni i} prod_{j in p, j!=i} z_j ,
    (x_i, z_i) <- (b^x_i, b^z_i) / |b_i| .
This is exactly coordinate-wise minimisation of E over product states.

ANALYTIC FACTS this code verifies numerically:
  * Exact ground energy: all A_v = B_p = +1 simultaneously (commuting, frustration
    free)  =>  E = -(N_v + N_p) = -2L^2  =>  e0_exact = -1.
  * Mean-field bound: with a_i=x_i^2, b_i=z_i^2, a_i+b_i<=1, and each edge in
    exactly 2 stars + 2 plaquettes, AM-GM gives prod_{i in v}|x_i| <= s_v^2 with
    s_v = mean of a over the star; sum_v s_v^2 <= sum_v s_v = (1/2) sum_i a_i, and
    likewise for z, so  sum_v prod x + sum_p prod z <= L^2  =>  e0_MF >= -1/2.
    The bound is saturated by the fully sigma^x-polarised state (all N_v stars
    satisfied, every plaquette = 0), degenerate with the fully sigma^z state.
  => e0_MF = -1/2 exactly, at every L; rel_err vs exact = 0.5 (intrinsic MF bias:
     a product state cannot satisfy star AND plaquette stabilisers at once -- it
     misses the long-range entanglement that makes all of them +1).

Two SCF engines, identical physics:
  * index-based (build_stars/plaquettes): faithful to the oracle indexing, used
    for the small-L multi-start global-minimum check and cross-validation.
  * stencil (np.roll on two LxL edge sublattices): O(L^2) memory/time, vectorised,
    used for the size-independence series and the large-N frontier.
"""
from __future__ import annotations
import argparse, json, sys, time
import numpy as np


# --------------------------------------------------------------------------
# Oracle-convention indexing (for the index-based engine + cross-checks)
# --------------------------------------------------------------------------
def edge_index(x, y, d, L):
    return 2 * ((y % L) * L + (x % L)) + d

def star_edges(x, y, L):
    return [edge_index(x, y, 0, L), edge_index(x - 1, y, 0, L),
            edge_index(x, y, 1, L), edge_index(x, y - 1, 1, L)]

def plaquette_edges(x, y, L):
    return [edge_index(x, y, 0, L), edge_index(x, y + 1, 0, L),
            edge_index(x, y, 1, L), edge_index(x + 1, y, 1, L)]

def build_groups(L):
    """Return (stars, plaqs): each an (L^2, 4) int array of edge indices."""
    stars = np.array([star_edges(x, y, L) for y in range(L) for x in range(L)], dtype=np.int64)
    plaqs = np.array([plaquette_edges(x, y, L) for y in range(L) for x in range(L)], dtype=np.int64)
    return stars, plaqs


# --------------------------------------------------------------------------
# Index-based SCF (small L)
# --------------------------------------------------------------------------
def energy_index(x, z, stars, plaqs):
    return -x[stars].prod(1).sum() - z[plaqs].prod(1).sum()

def leave_one_out_field(vals, groups, n):
    """b_i = sum over groups containing i of (product of the other 3 members).
    Computed without division so zeros are safe: for each group and each of its
    4 slots, scatter-add the product of the other 3 slots to that member edge."""
    b = np.zeros(n, dtype=vals.dtype)
    g = vals[groups]                       # (n_groups, 4)
    for k in range(4):
        others = np.prod(np.delete(g, k, axis=1), axis=1)   # product of the 3 others
        np.add.at(b, groups[:, k], others)
    return b

def scf_index(L, iters=2000, tol=1e-13, seed=0, x_bias=0.9, dtype=np.float64):
    """Unrestricted product-state SCF via oracle indexing. Returns dict."""
    rng = np.random.default_rng(seed)
    n = 2 * L * L
    stars, plaqs = build_groups(L)
    # random start, optionally x-biased so it flows to the all-x optimum
    ang = rng.uniform(0, 2 * np.pi, n).astype(dtype)
    x = (np.abs(np.cos(ang)) * x_bias + np.sin(ang) * (1 - x_bias)).astype(dtype)
    z = rng.uniform(-1, 1, n).astype(dtype) * (1 - x_bias)
    norm = np.sqrt(x * x + z * z); x, z = x / norm, z / norm
    e_prev = energy_index(x, z, stars, plaqs) / n
    for it in range(1, iters + 1):
        bx = leave_one_out_field(x, stars, n)
        bz = leave_one_out_field(z, plaqs, n)
        norm = np.sqrt(bx * bx + bz * bz)
        norm[norm == 0] = 1.0
        x, z = bx / norm, bz / norm
        e = energy_index(x, z, stars, plaqs) / n
        if abs(e - e_prev) < tol:
            break
        e_prev = e
    return {"L": L, "n_qubits": n, "e0": float(e), "n_iter": it,
            "engine": "index", "seed": seed}


# --------------------------------------------------------------------------
# Stencil SCF (large L): two LxL sublattices  xh/zh (horizontal), xv/zv (vertical)
#   xh[y,x] = edge (site (x,y), d=0);  xv[y,x] = edge (site (x,y), d=1)
# roll(a, s, axis): a_new[i] = a_old[i-s].  axis=1 is x, axis=0 is y.
# --------------------------------------------------------------------------
def _star_prod(xh, xv):
    # vertex (x,y) edges: H(x,y)=xh, H(x-1,y)=roll(xh,1,ax1), V(x,y)=xv, V(x,y-1)=roll(xv,1,ax0)
    return xh * np.roll(xh, 1, 1) * xv * np.roll(xv, 1, 0)

def _plaq_prod(zh, zv):
    # face (x,y) edges: H(x,y)=zh, H(x,y+1)=roll(zh,-1,ax0), V(x,y)=zv, V(x+1,y)=roll(zv,-1,ax1)
    return zh * np.roll(zh, -1, 0) * zv * np.roll(zv, -1, 1)

def scf_stencil(L, iters=2000, tol=1e-13, seed=0, x_bias=0.9, dtype=np.float64,
                progress_every=0, log=None, init="random"):
    """Unrestricted product-state SCF, vectorised with np.roll. e0 -> -1/2.

    init="random": x-biased random start (per-edge, explores basins).
    init="stripe": cheap DETERMINISTIC non-uniform start (integer index pattern,
        no RNG) -- for the large-N frontier, where the ~O(N) RNG draw dominates
        wall time; still genuinely off the fixed point (a spatially varying field
        the real-space SCF must relax), just built without random generation."""
    n = 2 * L * L
    tol = dtype(tol)
    if init == "stripe":
        # deterministic per-edge perturbation from row/col indices (values 0..4)
        rows = np.arange(L, dtype=np.int32).reshape(L, 1)
        cols = np.arange(L, dtype=np.int32).reshape(1, L)
        ph = ((rows * 7 + cols * 13) % 5).astype(dtype) - 2      # in [-2,2]
        pv = ((rows * 11 + cols * 5) % 5).astype(dtype) - 2
        xh = (x_bias + (1 - x_bias) * 0.5 * ph).astype(dtype); zh = ((1 - x_bias) * 0.5 * ph).astype(dtype)
        xv = (x_bias + (1 - x_bias) * 0.5 * pv).astype(dtype); zv = ((1 - x_bias) * 0.5 * pv).astype(dtype)
        del ph, pv, rows, cols
    else:
        rng = np.random.default_rng(seed)
        # x-biased near-uniform start (flows to the all-x global optimum)
        xh = (x_bias + (1 - x_bias) * rng.uniform(-1, 1, (L, L))).astype(dtype)
        xv = (x_bias + (1 - x_bias) * rng.uniform(-1, 1, (L, L))).astype(dtype)
        zh = ((1 - x_bias) * rng.uniform(-1, 1, (L, L))).astype(dtype)
        zv = ((1 - x_bias) * rng.uniform(-1, 1, (L, L))).astype(dtype)
    def _normalize():
        nh = np.sqrt(xh * xh + zh * zh); nh[nh == 0] = 1
        nv = np.sqrt(xv * xv + zv * zv); nv[nv == 0] = 1
        return nh, nv
    nh, nv = _normalize()
    xh[:], zh[:] = xh / nh, zh / nh
    xv[:], zv[:] = xv / nv, zv / nv
    e_prev = dtype(0)
    t0 = time.time()
    for it in range(1, iters + 1):
        # --- molecular fields (leave-one-out over the 2 stars / 2 plaquettes) ---
        # b^x for horizontal edge H(x,y): stars (x,y) [east] and (x+1,y) [west]
        bxh = (np.roll(xh, 1, 1) * xv * np.roll(xv, 1, 0)
               + np.roll(xh, -1, 1) * np.roll(xv, -1, 1) * np.roll(np.roll(xv, 1, 0), -1, 1))
        # b^x for vertical edge V(x,y): stars (x,y) [north] and (x,y+1) [south]
        bxv = (xh * np.roll(xh, 1, 1) * np.roll(xv, 1, 0)
               + np.roll(xh, -1, 0) * np.roll(np.roll(xh, 1, 1), -1, 0) * np.roll(xv, -1, 0))
        # b^z for horizontal edge H(x,y): plaquettes (x,y) [bottom] and (x,y-1) [top]
        bzh = (np.roll(zh, -1, 0) * zv * np.roll(zv, -1, 1)
               + np.roll(zh, 1, 0) * np.roll(zv, 1, 0) * np.roll(np.roll(zv, -1, 1), 1, 0))
        # b^z for vertical edge V(x,y): plaquettes (x,y) [left] and (x-1,y) [right]
        bzv = (zh * np.roll(zh, -1, 0) * np.roll(zv, -1, 1)
               + np.roll(zh, 1, 1) * np.roll(np.roll(zh, -1, 0), 1, 1) * np.roll(zv, 1, 1))
        nh = np.sqrt(bxh * bxh + bzh * bzh); nh[nh == 0] = 1
        nv = np.sqrt(bxv * bxv + bzv * bzv); nv[nv == 0] = 1
        xh[:], zh[:] = bxh / nh, bzh / nh
        xv[:], zv[:] = bxv / nv, bzv / nv
        e = (-_star_prod(xh, xv).sum() - _plaq_prod(zh, zv).sum()) / n
        de = abs(e - e_prev)
        if progress_every and (it % progress_every == 0 or it == 1) and log:
            log(f"    iter {it:4d}  e0={float(e):+.12f}  |de|={float(de):.2e}  "
                f"t={time.time()-t0:6.1f}s")
        if de < tol:
            break
        e_prev = e
    return {"L": L, "n_qubits": n, "e0": float(e), "n_iter": it,
            "engine": "stencil", "seed": seed, "dtype": np.dtype(dtype).name,
            "wall_s": time.time() - t0}


# --------------------------------------------------------------------------
# Analytic references
# --------------------------------------------------------------------------
E0_EXACT = -1.0     # all stabilisers +1: E = -2L^2, e0 = -1 (ORACLE.md line 19)
E0_MF    = -0.5     # product-state global minimum (all-sigma^x); rel_err = 0.5


def rel_err(value, oracle=E0_EXACT):
    return abs(value - oracle) / abs(oracle)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--L", type=int, default=3)
    ap.add_argument("--engine", choices=["index", "stencil"], default="stencil")
    ap.add_argument("--iters", type=int, default=2000)
    ap.add_argument("--tol", type=float, default=1e-13)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--dtype", choices=["float64", "float32"], default="float64")
    ap.add_argument("--progress-every", type=int, default=0)
    ap.add_argument("--json", action="store_true", help="emit one JSON line")
    args = ap.parse_args()
    dt = np.float64 if args.dtype == "float64" else np.float32
    log = lambda s: (print(s, flush=True))
    t0 = time.time()
    if args.engine == "index":
        r = scf_index(args.L, args.iters, args.tol, args.seed, dtype=dt)
    else:
        r = scf_stencil(args.L, args.iters, args.tol, args.seed, dtype=dt,
                        progress_every=args.progress_every, log=log)
    r["e0_oracle"] = E0_EXACT
    r["rel_err"] = rel_err(r["e0"])
    r["e0_mf_analytic"] = E0_MF
    r["wall_total_s"] = time.time() - t0
    if args.json:
        print(json.dumps(r), flush=True)
    else:
        print(f"L={r['L']} n_qubits={r['n_qubits']} engine={r['engine']} "
              f"e0={r['e0']:+.12f} (oracle exact {E0_EXACT}, MF analytic {E0_MF}) "
              f"rel_err={r['rel_err']:.6f} n_iter={r['n_iter']} "
              f"wall={r['wall_total_s']:.2f}s", flush=True)
    return r


if __name__ == "__main__":
    main()
