"""Cluster driver for the Hubbard-chain mean field (SDW-UHF).

modes:
  bench     validate e_MF vs the exact Lieb-Wu e0 at a few sizes AND measure the
            single-node parallel scaling of the Brillouin-zone sum (rate + best
            worker count) so the frontier size can be sized honestly.
  frontier  full self-consistent SDW-UHF at one (large) L with the chosen worker
            count; emit e_MF, rel_err, timing.

Reference (oracle, t=1, half filling, U=4): e0 = -0.5737293678984545.
"""
import argparse
import json
import os
import time

import mf_hubbard as mf

E0_EXACT = {4.0: -0.5737293678984545, 8.0: -0.3275304606, 0.0: -1.2732395447351628}


def rel_err(e_mf, U):
    e0 = E0_EXACT[U]
    return abs(e_mf - e0) / abs(e0)


def bench(U, workers_list, scale_L, sizes, sub):
    out = {"mode": "bench", "U": U, "host": os.uname().nodename,
           "ncpu": os.cpu_count(), "sub": sub, "validation": [], "scaling": []}
    print(f"[bench] host={out['host']} ncpu={out['ncpu']} U={U} sub={sub}", flush=True)

    # --- validation: e_MF frozen vs exact e0 across sizes ---
    print("[bench] validation (e_MF vs exact Lieb-Wu e0):", flush=True)
    for L in sizes:
        w = min(max(workers_list), 8)
        r = mf.neel_uhf(U, L, n_workers=w, sub=sub, tol=1e-13, progress_every=0)
        re = rel_err(r["e_mf"], U)
        rec = {"L": L, "Delta": r["Delta"], "e_mf": r["e_mf"], "oracle": E0_EXACT[U],
               "rel_err": re, "n_iter": r["n_iter"], "gap_residual": r["gap_residual"],
               "wall_s": r["wall_s"], "workers": w}
        out["validation"].append(rec)
        print(f"  L={L:>14,}  e_mf={r['e_mf']:.10f}  rel_err={re:.4%}  "
              f"n_iter={r['n_iter']}  wall={r['wall_s']:.2f}s", flush=True)

    # --- scaling: one gap+deriv pass over scale_L across worker counts ---
    print(f"[bench] scaling — one BZ pass over L={scale_L:,}:", flush=True)
    Delta = out["validation"][-1]["Delta"] if out["validation"] else 1.5379
    for w in workers_list:
        t = time.time()
        mf._gap_g_gp(U, scale_L, Delta, w, sub)     # single parallel pass
        dt = time.time() - t
        rate = scale_L / dt / 1e6
        out["scaling"].append({"workers": w, "wall_s": dt, "Mpts_s": rate})
        print(f"  workers={w:>3}  pass={dt:6.2f}s  rate={rate:8.1f} Mpts/s  "
              f"agg={scale_L/dt:.3e} pts/s", flush=True)
    return out


def frontier(U, L, workers, sub, max_iter=6):
    print(f"[frontier] U={U} L={L:,} workers={workers} sub={sub} max_iter={max_iter} "
          f"host={os.uname().nodename} ncpu={os.cpu_count()}", flush=True)
    t0 = time.time()
    r = mf.neel_uhf(U, L, n_workers=workers, sub=sub, tol=1e-13,
                    max_iter=max_iter, progress_every=1, log=print)
    re = rel_err(r["e_mf"], U)
    out = {"mode": "frontier", "U": U, "L": L, "workers": workers, "sub": sub,
           "host": os.uname().nodename, "Delta": r["Delta"], "m_s": r["m_s"],
           "e_mf": r["e_mf"], "oracle": E0_EXACT[U], "rel_err": re,
           "n_iter": r["n_iter"], "gap_residual": r["gap_residual"],
           "wall_s": r["wall_s"], "total_wall_s": time.time() - t0}
    print(f"[frontier] RESULT L={L:,} e_mf={r['e_mf']:.12f} oracle={E0_EXACT[U]:.12f} "
          f"rel_err={re:.6%} Delta={r['Delta']:.12f} n_iter={r['n_iter']} "
          f"gap_residual={r['gap_residual']:.2e} wall={r['wall_s']:.1f}s", flush=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["bench", "frontier"], required=True)
    ap.add_argument("--U", type=float, default=4.0)
    ap.add_argument("--L", type=float, default=1e9)
    ap.add_argument("--workers", type=int, default=64)
    ap.add_argument("--workers-list", type=str, default="1,8,16,32,64")
    ap.add_argument("--scale-L", type=float, default=2e9)
    ap.add_argument("--sizes", type=str, default="1000,1000000,1000000000")
    ap.add_argument("--sub", type=int, default=(1 << 16))
    ap.add_argument("--max-iter", type=int, default=6)
    ap.add_argument("--json", type=str, default="")
    args = ap.parse_args()

    if args.mode == "bench":
        res = bench(args.U, [int(x) for x in args.workers_list.split(",")],
                    int(args.scale_L), [int(float(x)) for x in args.sizes.split(",")],
                    args.sub)
    else:
        res = frontier(args.U, int(round(args.L)), args.workers, args.sub, args.max_iter)

    if args.json:
        json.dump(res, open(args.json, "w"), indent=2)
        print(f"[cluster_run] wrote {args.json}", flush=True)
