"""Combine MAIN (Dc-convergence + tau->0, beta<=24) and DEEP (tau=0.025, beta up to 48)
LTRG frontier grids into a single u(beta) -> e0 estimate for 1D Hubbard U=4.

MAIN: Dc in {100,150}, tau in {0.05,0.025}, beta in {8..24}, L in {512,8192}.
DEEP: Dc=150, tau=0.025, beta in {24,32,40,48}, L=8192.

Pipeline:
 1. MAIN tau->0 (linear in tau^2) per (L=8192, Dc, beta); record slope (Trotter coeff).
 2. Dc->inf Richardson (linear in 1/Dc) from Dc={100,150} on the tau->0 MAIN curve.
 3. DEEP is single-tau: Trotter-correct u_DEEP(beta) -= slope_bar * (0.025^2), slope_bar
    = mean MAIN Dc=150 tau^2 slope over the deep-overlap betas (slope ~ beta-independent).
 4. Combined tau->0 curve u(beta): MAIN(Dc=150) for beta<=24, DEEP_corr for beta>24.
 5. T^2 extrapolation u(beta)=e0 + a/beta^2 on the largest betas -> e0; rel_err vs oracle.
"""
import argparse
import csv
from collections import defaultdict

import numpy as np

ORACLE = -0.5737293678984545


def load(path):
    out = []
    with open(path) as f:
        for r in csv.DictReader(f):
            out.append({k: (int(float(v)) if k in ("L", "Dc") else float(v)) for k, v in r.items()})
    return out


def tau0(rows, L, Dc, beta):
    sel = sorted((r["tau"], r["energy_per_site"]) for r in rows
                 if r["L"] == L and r["Dc"] == Dc and abs(r["beta"] - beta) < 1e-9)
    if not sel:
        return None
    if len(sel) == 1:
        return sel[0][1], 0.0
    x = np.array([s[0] for s in sel]) ** 2
    y = np.array([s[1] for s in sel])
    A = np.vstack([np.ones_like(x), x]).T
    c, *_ = np.linalg.lstsq(A, y, rcond=None)
    return float(c[0]), float(c[1])  # (u_tau0, slope d u / d tau^2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True)
    ap.add_argument("--deep", default=None)
    ap.add_argument("--plot", default=None)
    args = ap.parse_args()

    M = load(args.main)
    Lm = max(r["L"] for r in M)               # 8192 (thermodynamic)
    betas_M = sorted({r["beta"] for r in M})
    Dcs_M = sorted({r["Dc"] for r in M})
    print(f"MAIN: L_thermo={Lm} Dcs={Dcs_M} betas={betas_M}")

    print(f"\n=== MAIN tau->0, per beta, Dc-convergence (L={Lm}) ===")
    print(f"{'beta':>5} " + " ".join(f"Dc{d:>4}" for d in Dcs_M) + f" {'Dc->inf':>9} {'slope150':>9} {'rel_err':>9}")
    curve = {}          # beta -> tau0, Dc->inf value
    slopes150 = []
    for b in betas_M:
        vals = {}
        for d in Dcs_M:
            r = tau0(M, Lm, d, b)
            if r:
                vals[d] = r[0]
                if d == 150:
                    slopes150.append(r[1])
        # Richardson in 1/Dc from the two Dc (linear): u_inf = u2 + (u2-u1)/((Dc2/Dc1)-1)... use lstsq
        if len(vals) >= 2:
            ds = np.array(sorted(vals))
            ys = np.array([vals[d] for d in ds])
            A = np.vstack([np.ones_like(ds, float), 1.0 / ds]).T
            uinf = float(np.linalg.lstsq(A, ys, rcond=None)[0][0])
        else:
            uinf = list(vals.values())[0]
        u150 = vals.get(150, uinf)
        curve[b] = (u150, uinf)
        rel = abs(uinf - ORACLE) / abs(ORACLE)
        row = " ".join(f"{vals.get(d, float('nan')):>6.5f}" for d in Dcs_M)
        sl = slopes150[-1] if slopes150 else float('nan')
        print(f"{b:>5.0f} {row} {uinf:>9.6f} {sl:>9.4f} {rel:>9.2e}")

    slope_bar = float(np.mean(slopes150)) if slopes150 else 0.0
    print(f"\nmean Dc=150 Trotter slope (du/d tau^2) = {slope_bar:.4f}")

    # DEEP
    combined = {b: curve[b][0] for b in betas_M}   # Dc=150 tau->0 (MAIN)
    combined_inf = {b: curve[b][1] for b in betas_M}
    if args.deep:
        D = load(args.deep)
        Ld = max(r["L"] for r in D)
        betas_D = sorted({r["beta"] for r in D})
        print(f"\n=== DEEP: Dc=150 tau=0.025 L={Ld}, Trotter-corrected by slope*tau^2 ===")
        print(f"{'beta':>5} {'u_raw':>10} {'u_corr':>10} {'rel_err':>9} {'maxdisc':>9}")
        tau_d = 0.025
        for b in betas_D:
            sel = [r for r in D if r["L"] == Ld and r["Dc"] == 150 and abs(r["beta"] - b) < 1e-9]
            if not sel:
                continue
            u_raw = sel[0]["energy_per_site"]
            u_corr = u_raw - slope_bar * tau_d ** 2
            md = sel[0]["max_discarded"]
            rel = abs(u_corr - ORACLE) / abs(ORACLE)
            print(f"{b:>5.0f} {u_raw:>10.6f} {u_corr:>10.6f} {rel:>9.2e} {md:>9.2e}")
            if b > max(betas_M) or b not in combined:
                combined[b] = u_corr
            elif abs(b - max(betas_M)) < 1e-9:
                print(f"      (overlap beta={b}: MAIN_tau0={curve[b][0]:.6f} vs DEEP_corr={u_corr:.6f})")

    # T^2 extrapolation of the combined tau->0 curve
    bs = np.array(sorted(combined))
    us = np.array([combined[b] for b in bs])
    print(f"\n=== combined tau->0 u(beta) curve (Dc=150) ===")
    for b, u in zip(bs, us):
        print(f"  beta={b:>4.0f}  u={u:.6f}  rel_err={abs(u-ORACLE)/abs(ORACLE):.2e}")

    for nlast in (3, 4, 5):
        if len(bs) >= nlast:
            xb = 1.0 / bs[-nlast:] ** 2
            yb = us[-nlast:]
            A = np.vstack([np.ones_like(xb), xb]).T
            e0 = float(np.linalg.lstsq(A, yb, rcond=None)[0][0])
            print(f"T^2 extrap (last {nlast} betas {bs[-nlast:].astype(int)}): e0={e0:.7f}  rel_err={abs(e0-ORACLE)/abs(ORACLE):.2e}")

    print(f"\noracle e0(U=4) = {ORACLE:.10f}")
    bmax = bs[-1]
    print(f"largest-beta point: beta={bmax:.0f}  u={combined[bmax]:.6f}  rel_err={abs(combined[bmax]-ORACLE)/abs(ORACLE):.2e}")

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.2, 4.2))
        ax.plot(bs, us, "o-", color="#2b6cb0", label="LTRG u(β), τ→0, Dc=150, L=8192")
        ax.axhline(ORACLE, color="k", ls="--", lw=1, label=f"Lieb–Wu e₀ = {ORACLE:.5f}")
        # T^2-window estimate from the pair passing blind gates (bond symmetry + stable a)
        if 24.0 in combined and 32.0 in combined:
            a24 = (combined[32.0] - combined[24.0]) / (1 / 32.0**2 - 1 / 24.0**2)
            e0w = combined[32.0] - a24 / 32.0**2
            ax.axhline(e0w, color="#2f855a", ls=":", lw=1.2,
                       label=f"T² fit e₀ (β=24–32) = {e0w:.5f}")
        if bs[-1] > 34:
            ax.axvspan(34, bs[-1] + 2, color="#c53030", alpha=0.08)
            ax.text(0.985, 0.03, "β>34: truncation drift (Dc=150)\nfails bond-symmetry gate",
                    transform=ax.transAxes, ha="right", va="bottom", fontsize=7, color="#c53030")
        ax.set_xlabel("β (inverse temperature)")
        ax.set_ylabel("u = ⟨H⟩/N")
        ax.set_title("1D Hubbard U/t=4, half filling — LTRG → ground state")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(args.plot, dpi=130)
        print(f"plot -> {args.plot}")


if __name__ == "__main__":
    main()
