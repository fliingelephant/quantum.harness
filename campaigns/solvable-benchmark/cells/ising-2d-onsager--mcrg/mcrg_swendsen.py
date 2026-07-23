#!/usr/bin/env python3
"""Swendsen MCRG for the 2D square-lattice Ising model at fixed coupling K.

Method (skills/method-mcrg/SKILL.md): sample the unbiased Boltzmann ensemble
at the exact critical coupling, block-spin b=3 majority over successive levels,
accumulate fine-coarse (A) and coarse-coarse (B) connected covariances of the
13 even + 5 odd operators per adjacent level pair, solve A = J^T B for the RG
Jacobian, and read exponents from its leading eigenvalues (y = ln lambda / ln 3).
This is the card's zero-bias (Swendsen) limit of the variational formulation
(SKILL.md Details step 7); sampling follows the card's Metropolis/Wolff route
(SKILL.md Select software) with two engine choices dictated by correctness:

- 3-color heat-bath sweeps (color = (i+j) mod 3), NOT 2-color checkerboard:
  L = 3^k tori are odd, so the 2-coloring is inconsistent across the periodic
  seam (same-color neighbors -> synchronous-update bias, measured +0.0027 at
  L=81); (i+j) mod 3 is seam-consistent for L % 3 == 0. Heat-bath, NOT
  synchronous Metropolis: min(1, e^dact) auto-accept is deterministic and
  locks into blinker 2-cycles (observed: u frozen at +0.02408, sigma=0).
  Heat-bath resamples each site from its exact conditional - strictly
  stochastic blocked Gibbs, provably ergodic.
- Wolff cluster kicks (numpy frontier BFS) remove critical slowing down at
  the unbiased fixed point, as in the card's worked example (Metropolis+Wolff,
  SKILL.md Worked examples row 1810.09579).

Walkers are independent processes (wide-and-short geometry); the JAX kernels
(jit) run single-threaded per walker. Validated locally against the exact
finite-L internal energy from Kaufman's logZ (oracle.py derivative):
u(L=81, Kc) reproduced within 0.5 blocked-SE on 3 seeds.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import resource
import time
from multiprocessing import Process
from pathlib import Path

os.environ.setdefault("JAX_PLATFORMS", "cpu")
os.environ.setdefault("JAX_ENABLE_X64", "true")
os.environ.setdefault("XLA_FLAGS", "--xla_cpu_multi_thread_eigen=false "
                      "intra_op_parallelism_threads=1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np

KC_EXACT = math.log(1.0 + math.sqrt(2.0)) / 2.0   # 0.4406867935...
LN_B = math.log(3.0)

EVEN_SHAPES = (
    ((0, 0), (1, 0)), ((0, 0), (1, 1)), ((0, 0), (2, 0)), ((0, 0), (2, 1)),
    ((0, 0), (2, 2)), ((0, 0), (3, 0)), ((0, 0), (3, 1)),
    ((0, 0), (1, 0), (0, 1), (1, 1)), ((0, 0), (1, 1), (2, 0), (1, -1)),
    ((0, 0), (-1, 0), (1, 0), (0, 1)), ((0, 0), (-1, 0), (1, 0), (-1, 1)),
    ((0, 0), (0, 1), (1, 0), (-1, 1)), ((0, 0), (0, 1), (1, 0), (-1, -1)),
)
ODD_SHAPES = (
    ((0, 0),), ((0, 0), (0, -1), (-1, 0)), ((0, 0), (-1, 0), (1, 0)),
    ((0, 0), (1, -1), (-1, 0)), ((0, 0), (1, -1), (-1, -1)),
)


def canonical(shape):
    xmin = min(x for x, _ in shape)
    ymin = min(y for _, y in shape)
    return tuple(sorted((x - xmin, y - ymin) for x, y in shape))


def orbit(shape):
    variants = set()
    for reflect in (False, True):
        for rotation in range(4):
            t = []
            for x, y in shape:
                if reflect:
                    x = -x
                for _ in range(rotation):
                    x, y = -y, x
                t.append((x, y))
            variants.add(canonical(t))
    return tuple(sorted(variants))


EVEN_ORBITS = tuple(orbit(s) for s in EVEN_SHAPES)
ODD_ORBITS = tuple(orbit(s) for s in ODD_SHAPES)


def levels_for(size):
    n = 0
    while size % 3 == 0 and size // 3 >= 9:
        n += 1
        size //= 3
    return n


def make_kernels(size, kappa):
    import jax
    import jax.numpy as jnp

    ii, jj = np.meshgrid(np.arange(size), np.arange(size), indexing="ij")
    masks = [jnp.asarray((ii + jj) % 3 == c) for c in range(3)]
    nn_vals = np.arange(-4, 5)
    p_table = jnp.asarray(1.0 / (1.0 + np.exp(-2.0 * kappa * nn_vals)),
                          dtype=jnp.float32)

    def sweep(s, key):
        for c in range(3):
            key, sub = jax.random.split(key)
            nn = (jnp.roll(s, 1, 0) + jnp.roll(s, -1, 0)
                  + jnp.roll(s, 1, 1) + jnp.roll(s, -1, 1))
            p_up = p_table[(nn + 4).astype(jnp.int32)]
            u = jax.random.uniform(sub, s.shape, dtype=jnp.float32)
            new = jnp.where(u < p_up, 1, -1).astype(jnp.int8)
            s = jnp.where(masks[c], new, s)
        return s, key

    def op_vector(s, orbits):
        vals = []
        for shapes in orbits:
            tot = jnp.int64(0)
            for shape in shapes:
                p = s
                for dx, dy in shape[1:]:
                    p = p * jnp.roll(s, shift=(-dx, -dy), axis=(0, 1))
                tot = tot + jnp.sum(p, dtype=jnp.int64)
            vals.append(tot)
        return jnp.stack(vals).astype(jnp.float64)

    n_lv = levels_for(size)

    def measure(s):
        se, so = [], []
        cur = s
        for _ in range(n_lv + 1):
            se.append(op_vector(cur, EVEN_ORBITS))
            so.append(op_vector(cur, ODD_ORBITS))
            c = cur.shape[0] // 3
            if c >= 9:
                bs = cur.reshape(c, 3, c, 3).sum(axis=(1, 3))
                cur = jnp.where(bs > 0, 1, -1).astype(jnp.int8)
        return jnp.stack(se), jnp.stack(so)

    return jax.jit(sweep), jax.jit(measure), n_lv


def wolff(flat, size, p_add, rng):
    seed = rng.integers(size * size)
    spin0 = flat[seed]
    in_cl = np.zeros(size * size, dtype=bool)
    in_cl[seed] = True
    frontier = np.array([seed], dtype=np.int64)
    while frontier.size:
        x, y = frontier // size, frontier % size
        nbrs = np.concatenate([
            ((x + 1) % size) * size + y, ((x - 1) % size) * size + y,
            x * size + (y + 1) % size, x * size + (y - 1) % size])
        nbrs = nbrs[(flat[nbrs] == spin0) & ~in_cl[nbrs]]
        if nbrs.size == 0:
            break
        nbrs = np.unique(nbrs[rng.random(nbrs.size) < p_add])
        in_cl[nbrs] = True
        frontier = nbrs
    flat[in_cl] = -spin0
    return int(in_cl.sum())


def walker_main(walker, args, deadline, run_dir):
    import jax
    import jax.numpy as jnp

    t0 = time.monotonic()
    ss = np.random.SeedSequence([args.seed, walker])
    np_seed, jax_seed = ss.generate_state(2)
    rng = np.random.default_rng(np_seed)
    key = jax.random.PRNGKey(int(jax_seed))
    sweep, measure, n_lv = make_kernels(args.size, args.kappa)
    p_add = 1.0 - math.exp(-2.0 * args.kappa)

    if args.start == "cold":
        s_np = np.ones((args.size, args.size), dtype=np.int8)
    else:
        s_np = (rng.integers(0, 2, (args.size, args.size), dtype=np.int8) * 2
                - 1).astype(np.int8)
    s = jnp.asarray(s_np)
    s, key = sweep(s, key)                      # trigger compiles
    se, so = measure(s)
    jax.block_until_ready(so)
    compile_s = time.monotonic() - t0

    ckpt = run_dir / f"walker-{walker:02d}.progress.json"
    final = run_dir / f"walker-{walker:02d}.npz"
    series_e, series_o, cl_sizes = [], [], []
    cycle_times = []
    last_ckpt = time.monotonic()
    phase, done = "therm", 0

    def checkpoint():
        tmp = ckpt.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "walker": walker, "phase": phase, "cycles": done,
            "elapsed_s": time.monotonic() - t0, "compile_s": compile_s}))
        tmp.replace(ckpt)

    total = args.therm_cycles + args.meas_cycles
    it = 0
    while True:
        now = time.monotonic()
        if it >= total and args.meas_cycles > 0:
            break
        if now > deadline - (2.0 * np.mean(cycle_times[-5:]) if cycle_times
                             else 0.0):
            break
        tc0 = time.monotonic()
        s, key = sweep(s, key)
        s_np = np.array(s)
        flat = s_np.reshape(-1)
        for _ in range(args.wolff_per_cycle):
            cl_sizes.append(wolff(flat, args.size, p_add, rng))
        s = jnp.asarray(s_np)
        if it >= args.therm_cycles:
            phase = "measure"
            se, so = measure(s)
            series_e.append(np.asarray(se))
            series_o.append(np.asarray(so))
        it += 1
        done = it
        cycle_times.append(time.monotonic() - tc0)
        if time.monotonic() - last_ckpt > 60.0:
            checkpoint()
            last_ckpt = time.monotonic()

    checkpoint()
    rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    np.savez_compressed(
        final.with_suffix(".tmp.npz"),
        series_e=np.array(series_e), series_o=np.array(series_o),
        cl_sizes=np.array(cl_sizes),
        meta=np.array([walker, done, args.therm_cycles, compile_s,
                       float(np.mean(cycle_times[1:]) if len(cycle_times) > 1
                             else 0.0), rss_kb, time.monotonic() - t0]))
    final.with_suffix(".tmp.npz").replace(final)


def jackknife_sector(A_list, B_list):
    """Pooled leading eigenvalue + leave-one-walker-out jackknife SE."""
    def lam(A, B):
        JT = np.linalg.lstsq(B.T, A.T, rcond=1e-10)[0].T
        return float(np.max(np.linalg.eigvals(JT).real))
    n = len(A_list)
    full = lam(sum(A_list) / n, sum(B_list) / n)
    if n < 2:
        return full, float("nan")
    loo = [lam((sum(A_list) - A_list[i]) / (n - 1),
               (sum(B_list) - B_list[i]) / (n - 1)) for i in range(n)]
    se = math.sqrt((n - 1) / n * sum((v - np.mean(loo)) ** 2 for v in loo))
    return full, se


def reduce_run(args, run_dir, wall_s):
    files = sorted(run_dir.glob("walker-*.npz"))
    n_lv = levels_for(args.size)
    N = args.size * args.size
    per_walker = []
    for f in files:
        z = np.load(f)
        if z["series_e"].shape[0] < 10:
            continue
        per_walker.append((z["series_e"], z["series_o"], z["cl_sizes"],
                           z["meta"]))
    walkers = len(per_walker)
    pairs = []
    for k in range(n_lv):
        A_e, B_e, A_o, B_o, lam_e_w, lam_o_w = [], [], [], [], [], []
        for se, so, _, _ in per_walker:
            fe, ce = se[:, k, :], se[:, k + 1, :]
            fo, co = so[:, k, :], so[:, k + 1, :]
            fe = fe - fe.mean(0)
            ce = ce - ce.mean(0)
            fo = fo - fo.mean(0)
            co = co - co.mean(0)
            n = fe.shape[0]
            A_e.append(fe.T @ ce / n)
            B_e.append(ce.T @ ce / n)
            A_o.append(fo.T @ co / n)
            B_o.append(co.T @ co / n)
        le, le_se = jackknife_sector(A_e, B_e)
        lo, lo_se = jackknife_sector(A_o, B_o)
        pairs.append({
            "pair": [k, k + 1],
            "fine_L": args.size // 3 ** k, "coarse_L": args.size // 3 ** (k + 1),
            "lambda_even": le, "lambda_even_se": le_se,
            "y_t": math.log(abs(le)) / LN_B,
            "y_t_se": le_se / abs(le) / LN_B,
            "lambda_odd": lo, "lambda_odd_se": lo_se,
            "y_h": math.log(abs(lo)) / LN_B,
            "y_h_se": lo_se / abs(lo) / LN_B,
        })
    u_w = [float(-se[:, 0, 0].mean() / N) for se, _, _, _ in per_walker]
    m_w = [float(np.abs(so[:, 0, 0]).mean() / N) for _, so, _, _ in per_walker]
    u, u_se = float(np.mean(u_w)), float(np.std(u_w, ddof=1)
                                         / math.sqrt(walkers))
    m, m_se = float(np.mean(m_w)), float(np.std(m_w, ddof=1)
                                         / math.sqrt(walkers))
    head = max((p for p in pairs if p["coarse_L"] >= 27),
               default=pairs[-1] if pairs else None,
               key=lambda p: p["pair"][0])
    samples = [int(se.shape[0]) for se, _, _, _ in per_walker]
    cl = np.concatenate([c for _, _, c, _ in per_walker])
    metas = np.array([mt for _, _, _, mt in per_walker])
    y_t = head["y_t"] if head else float("nan")
    y_h = head["y_h"] if head else float("nan")
    beta = (2.0 - y_h) / y_t if head else float("nan")
    beta_se = (math.sqrt((head["y_h_se"] / y_t) ** 2
                         + ((2.0 - y_h) * head["y_t_se"] / y_t ** 2) ** 2)
               if head else float("nan"))
    return {
        "config": {k: (str(v) if isinstance(v, Path) else v)
                   for k, v in vars(args).items()},
        "kc_exact": KC_EXACT,
        "walkers_reporting": walkers,
        "samples_per_walker": samples,
        "samples_total": int(sum(samples)),
        "pairs": pairs,
        "headline_pair": head["pair"] if head else None,
        "observables": {
            "y_t": {"value": y_t, "sigma": head["y_t_se"] if head else None,
                    "exact": 1.0},
            "y_h": {"value": y_h, "sigma": head["y_h_se"] if head else None,
                    "exact": 1.875},
            "beta_exponent": {"value": beta, "sigma": beta_se,
                              "exact": 0.125},
            "internal_energy_per_site": {"value": u, "sigma": u_se,
                                         "exact": args.u_exact},
            "abs_magnetization": {"value": m, "sigma": m_se},
        },
        "cluster_mean_fraction": float(cl.mean() / N),
        "runtime": {
            "wall_s": wall_s,
            "compile_s_median": float(np.median(metas[:, 3])),
            "cycle_s_median": float(np.median(metas[:, 4])),
            "rss_max_kb": int(metas[:, 5].max()),
            "walker_elapsed_s_max": float(metas[:, 6].max()),
        },
    }


def self_test():
    assert len(EVEN_ORBITS) == 13 and len(ODD_ORBITS) == 5
    for L in (9, 27):
        col = (np.add.outer(np.arange(L), np.arange(L))) % 3
        for c in range(3):
            m = col == c
            for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
                assert not np.any(m & np.roll(m, sh, ax))
    rng = np.random.default_rng(0)
    s = (rng.integers(0, 2, (9, 9), dtype=np.int8) * 2 - 1).astype(np.int8)
    bs = s.reshape(3, 3, 3, 3).sum(axis=(1, 3))
    assert np.array_equal(np.where(bs > 0, 1, -1), np.sign(bs))
    print("SELF_TEST ok orbits=13/5 coloring=independent block=majority",
          flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, required=True)
    ap.add_argument("--walkers", type=int, default=32)
    ap.add_argument("--kappa", type=float, default=KC_EXACT)
    ap.add_argument("--therm-cycles", type=int, default=300)
    ap.add_argument("--meas-cycles", type=int, default=0,
                    help="0 = run until --max-wall-s")
    ap.add_argument("--wolff-per-cycle", type=int, default=3)
    ap.add_argument("--start", choices=("hot", "cold"), default="hot")
    ap.add_argument("--max-wall-s", type=float, required=True)
    ap.add_argument("--seed", type=int, default=20260721)
    ap.add_argument("--u-exact", type=float, default=float("nan"))
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--run-dir", type=Path, required=True)
    args = ap.parse_args()
    self_test()
    if args.size % 3 or levels_for(args.size) < 1:
        raise ValueError("size must be 3^k * m with at least one 3x blocking")

    t0 = time.monotonic()
    deadline = t0 + args.max_wall_s - 240.0
    args.run_dir.mkdir(parents=True, exist_ok=True)
    print("RUNTIME " + json.dumps({
        "python": platform.python_version(), "platform": platform.platform(),
        "levels": levels_for(args.size)}), flush=True)
    print("CONFIG " + json.dumps({k: str(v) for k, v in vars(args).items()},
                                 sort_keys=True), flush=True)

    procs = [Process(target=walker_main, args=(w, args, deadline,
                                               args.run_dir), daemon=True)
             for w in range(args.walkers)]
    for p in procs:
        p.start()
    while any(p.is_alive() for p in procs):
        if time.monotonic() > deadline + 120.0:
            for p in procs:
                if p.is_alive():
                    p.terminate()
            break
        time.sleep(30.0)
        states = []
        for w in range(args.walkers):
            f = args.run_dir / f"walker-{w:02d}.progress.json"
            if f.exists():
                try:
                    states.append(json.loads(f.read_text()))
                except json.JSONDecodeError:
                    pass
        if states:
            cyc = [s["cycles"] for s in states]
            print("PROGRESS " + json.dumps({
                "elapsed_s": round(time.monotonic() - t0, 1),
                "walkers_reporting": len(states),
                "cycles_min": min(cyc), "cycles_median": int(np.median(cyc)),
                "cycles_max": max(cyc),
                "phase": states[int(np.argmin(cyc))]["phase"]}), flush=True)
    for p in procs:
        p.join(timeout=60.0)

    result = reduce_run(args, args.run_dir, time.monotonic() - t0)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, indent=2) + "\n")
    tmp.replace(args.output)
    print("RESULT " + json.dumps(result["observables"], sort_keys=True),
          flush=True)


if __name__ == "__main__":
    main()
