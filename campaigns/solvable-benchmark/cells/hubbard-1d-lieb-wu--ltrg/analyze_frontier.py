"""Analyze an LTRG frontier grid.csv: tau->0 (linear in tau^2) per (L,Dc,beta),
Dc-convergence, and beta->inf T^2 extrapolation of u(beta) -> e0, with rel_err
vs the Lieb-Wu oracle e0(U). Emits a summary table and (optionally) a u(beta) plot.

Usage: python analyze_frontier.py <grid.csv> [--oracle -0.5737293679] [--plot out.png]
"""
import argparse
import csv
from collections import defaultdict

import numpy as np

ORACLE_U4 = -0.5737293678984545  # Lieb-Wu e0(U=4), thermodynamic


def load(path):
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            rows.append({k: (float(v) if k not in ("L", "Dc", "chi_a", "chi_b") else int(float(v)))
                         for k, v in r.items()})
    return rows


def tau0_fit(taus, energies):
    """Linear fit u = a + b*tau^2; return (a=u(tau->0), rms)."""
    x = np.array(taus) ** 2
    y = np.array(energies)
    if len(x) == 1:
        return y[0], 0.0
    A = np.vstack([np.ones_like(x), x]).T
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    return float(coef[0]), float(np.sqrt(np.mean((y - A @ coef) ** 2)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("grid")
    ap.add_argument("--oracle", type=float, default=ORACLE_U4)
    ap.add_argument("--plot", default=None)
    ap.add_argument("--u0", action="store_true", help="compare to U=0 free-fermion thermo curve")
    args = ap.parse_args()

    rows = load(args.grid)
    Ls = sorted({r["L"] for r in rows})
    Dcs = sorted({r["Dc"] for r in rows})
    betas = sorted({r["beta"] for r in rows})
    taus = sorted({r["tau"] for r in rows})
    U = rows[0]["U"]
    print(f"grid: U={U} Ls={Ls} Dcs={Dcs} betas={betas} taus={taus}")
    print(f"oracle e0 = {args.oracle:.10f}\n")

    # tau->0 per (L, Dc, beta)
    tau0 = {}
    for L in Ls:
        for Dc in Dcs:
            for b in betas:
                sel = [(r["tau"], r["energy_per_site"]) for r in rows
                       if r["L"] == L and r["Dc"] == Dc and r["beta"] == b]
                if not sel:
                    continue
                sel.sort()
                a, rms = tau0_fit([s[0] for s in sel], [s[1] for s in sel])
                tau0[(L, Dc, b)] = (a, rms)

    Lmax, Dcmax = max(Ls), max(Dcs)
    print(f"=== u(beta) at L={Lmax}, Dc={Dcmax} (tau->0), rel_err vs oracle ===")
    print(f"{'beta':>6} {'u_tau0':>13} {'rel_err':>11} {'maxdisc':>10} {'chi':>5}")
    curve = []
    for b in betas:
        if (Lmax, Dcmax, b) not in tau0:
            continue
        u, rms = tau0[(Lmax, Dcmax, b)]
        rel = abs(u - args.oracle) / abs(args.oracle)
        md = max((r["max_discarded"] for r in rows
                  if r["L"] == Lmax and r["Dc"] == Dcmax and r["beta"] == b), default=float("nan"))
        chi = max((r["chi_a"] for r in rows
                   if r["L"] == Lmax and r["Dc"] == Dcmax and r["beta"] == b), default=0)
        curve.append((b, u))
        print(f"{b:>6.1f} {u:>13.8f} {rel:>11.3e} {md:>10.2e} {chi:>5d}")

    # beta->inf T^2 extrapolation on the largest few beta
    if len(curve) >= 2:
        use = curve[-4:]
        xb = np.array([1.0 / c[0] ** 2 for c in use])
        yb = np.array([c[1] for c in use])
        A = np.vstack([np.ones_like(xb), xb]).T
        coef, *_ = np.linalg.lstsq(A, yb, rcond=None)
        e0_ex = float(coef[0])
        rel_ex = abs(e0_ex - args.oracle) / abs(args.oracle)
        print(f"\nT^2 extrap (beta->inf) using betas {[c[0] for c in use]}:")
        print(f"  e0_extrap = {e0_ex:.8f}   rel_err = {rel_ex:.3e}")

    # Dc convergence at the largest beta
    bmax = max(betas)
    print(f"\n=== Dc-convergence at beta={bmax}, L={Lmax} (tau->0) ===")
    prev = None
    for Dc in Dcs:
        if (Lmax, Dc, bmax) in tau0:
            u = tau0[(Lmax, Dc, bmax)][0]
            d = "" if prev is None else f"  Δ(vs prev Dc)={abs(u-prev):.2e}"
            print(f"  Dc={Dc:>4}: u={u:.8f}{d}")
            prev = u

    # L convergence at the largest beta, largest Dc
    print(f"\n=== L-convergence at beta={bmax}, Dc={Dcmax} (tau->0) ===")
    for L in Ls:
        if (L, Dcmax, bmax) in tau0:
            print(f"  L={L:>7}: u={tau0[(L, Dcmax, bmax)][0]:.8f}")

    if args.u0:
        from scipy.integrate import quad
        def u_free(beta):
            f = lambda k: 2 * (-2*np.cos(k)) / (1 + np.exp(beta*(-2*np.cos(k)))) / (2*np.pi)
            return quad(f, -np.pi, np.pi, limit=200)[0]
        print(f"\n=== U=0 check: LTRG(L={Lmax},Dc={Dcmax},tau->0) vs free-fermion thermo ===")
        print(f"{'beta':>6} {'u_LTRG':>13} {'u_free':>13} {'abs_err':>11}")
        for b in betas:
            if (Lmax, Dcmax, b) in tau0:
                u = tau0[(Lmax, Dcmax, b)][0]
                uf = u_free(b)
                print(f"{b:>6.1f} {u:>13.8f} {uf:>13.8f} {abs(u-uf):>11.3e}")

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 4))
        for Dc in Dcs:
            xs, ys = [], []
            for b in betas:
                if (Lmax, Dc, b) in tau0:
                    xs.append(b); ys.append(tau0[(Lmax, Dc, b)][0])
            ax.plot(xs, ys, "o-", label=f"Dc={Dc} (τ→0)")
        ax.axhline(args.oracle, color="k", ls="--", label=f"oracle e₀={args.oracle:.5f}")
        ax.set_xlabel("β"); ax.set_ylabel("u = ⟨H⟩/N")
        ax.set_title(f"LTRG 1D Hubbard U={U:.0f}, L={Lmax} (thermodynamic)")
        ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(args.plot, dpi=120)
        print(f"\nplot -> {args.plot}")


if __name__ == "__main__":
    main()
