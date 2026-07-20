"""Cluster driver: run the toric-code mean-field SCF at a series of sizes,
oracle-scale bug gate first then the largest-N frontier, with live progress and
incremental result writes (at most one size lost to a kill/OOM/timeout).

Each size confirms e0 -> -1/2 (the size-independent intrinsic MF bias vs the
exact e0 = -1).  Emits results.json with one record per size.
"""
import argparse, json, os, resource, sys, time, platform
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mf_toric as mf

RUSS_UNIT = 1 if platform.system() == "Darwin" else 1024   # ru_maxrss bytes vs KB


def peak_rss_gb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * RUSS_UNIT / 1e9


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", required=True, help="comma-separated L values")
    ap.add_argument("--dtype", choices=["float64", "float32"], default="float32")
    ap.add_argument("--iters", type=int, default=200)
    ap.add_argument("--tol", type=float, default=1e-7)
    ap.add_argument("--progress-every", type=int, default=1)
    ap.add_argument("--init", choices=["random", "stripe"], default="random")
    ap.add_argument("--out", default="results/results.json")
    args = ap.parse_args()
    dt = np.float64 if args.dtype == "float64" else np.float32
    sizes = [int(s) for s in args.sizes.split(",")]
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    log = lambda s: print(s, flush=True)

    log(f"host={platform.node()}  dtype={args.dtype}  sizes={sizes}  "
        f"cpus_avail={os.cpu_count()}  start={time.strftime('%H:%M:%S')}")
    log(f"ANALYTIC: exact e0 = -1 (all stabilisers +1); MF product-state min "
        f"e0 = -1/2 (all-sigma^x) => rel_err = 0.5, size-independent.")
    records = []
    for L in sizes:
        n = 2 * L * L
        gb_est = mf_bytes_per_L2(dt) * L * L / 1e9
        log(f"\n=== L={L}  n_qubits={n:,}  (~{gb_est:.0f} GB est) ===")
        t0 = time.time()
        r = mf.scf_stencil(L, iters=args.iters, tol=args.tol, seed=1, x_bias=0.9,
                           dtype=dt, progress_every=args.progress_every, log=log,
                           init=args.init)
        r["e0_oracle"] = mf.E0_EXACT
        r["rel_err"] = mf.rel_err(r["e0"])
        r["e0_mf_analytic"] = mf.E0_MF
        r["wall_s"] = time.time() - t0
        r["peak_rss_gb"] = peak_rss_gb()
        r["cpus_avail"] = os.cpu_count()
        records.append(r)
        log(f"--> L={L} e0={r['e0']:+.9f} rel_err={r['rel_err']:.6f} "
            f"n_iter={r['n_iter']} wall={r['wall_s']:.1f}s peakRSS={r['peak_rss_gb']:.1f}GB")
        # incremental write after every size
        out.write_text(json.dumps({"dtype": args.dtype, "host": platform.node(),
                                   "records": records}, indent=2))
    log(f"\nDONE  wrote {out}  ({len(records)} sizes)")


def mf_bytes_per_L2(dt):
    # empirical peak-RSS slope (Mac probe): ~120 (f64) / ~60 (f32) bytes per L^2
    return 120.0 if dt == np.float64 else 60.0


if __name__ == "__main__":
    main()
