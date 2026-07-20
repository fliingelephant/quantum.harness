#!/usr/bin/env python3
"""Aggregate the frontier combined_grid.csv.

Frontier grid: L huge (thermodynamic limit) so exact comparison is e0_thermo=-4/pi.
 - Dc=150: 3-tau {0.1,0.05,0.02}  -> HEADLINE tau->0 extrapolation
 - Dc=100: 4-tau {0.1,0.05,0.02,0.01} -> dc_delta + 3-vs-4-tau robustness check
 - Dc=200: 1-tau {0.05}            -> truncation-saturation spot check
Headline is Dc=150 (largest Dc with a full tau->0 study); Dc=200 is NOT the
headline (single tau). rel_err is vs the exact critical ground energy -4/pi.
"""
import csv, sys
from math import pi, sin, exp, log1p

path = sys.argv[1]
HEADLINE_DC = int(sys.argv[2]) if len(sys.argv) > 2 else 150
E0 = -4.0 / pi  # -1.2732395447351628


def f_exact(beta, n=200001):
    """Exact thermodynamic-limit free energy per site, J=h=1 (Pauli convention).

    JW free fermions: f = e0 - (1/(pi*beta)) * int_0^pi log1p(exp(-beta*eps(k))) dk,
    eps(k) = 4|sin(k/2)|.  Composite Simpson (n odd).  Small-T limit -> e0 - pi*T^2/24
    (CFT c=1/2, v=2) and beta->inf -> -4/pi, both to machine precision. [Analytic]
    """
    h = pi / (n - 1)
    s = 0.0
    for i in range(n):
        k = i * h
        g = log1p(exp(-beta * 4.0 * sin(k / 2.0)))
        w = 1.0 if i in (0, n - 1) else (4.0 if i % 2 == 1 else 2.0)
        s += w * g
    return E0 - (s * h / 3.0) / (pi * beta)


rows = list(csv.DictReader(open(path)))
BETA = float(rows[0]["beta"])
by_dc, fby_dc = {}, {}
for r in rows:
    by_dc.setdefault(int(r["Dc"]), []).append(
        (float(r["tau"]), float(r["energy_per_site"]), float(r["max_discarded"]))
    )
    fby_dc.setdefault(int(r["Dc"]), []).append(
        (float(r["tau"]), float(r["free_energy_per_site"]), float(r["max_discarded"]))
    )

def fit_tau0(pts):
    """energy = a + b*tau^2 OLS; returns (a, b, rms)."""
    xs = [t * t for t, _, _ in pts]; ys = [e for _, e, _ in pts]; n = len(xs)
    sx = sum(xs); sy = sum(ys); sxx = sum(x * x for x in xs); sxy = sum(x * y for x, y in zip(xs, ys))
    if n == 1 or n * sxx - sx * sx == 0.0:   # single point or degenerate (all-equal tau) -> mean, no slope
        return sy / n, 0.0, 0.0
    b = (n * sxy - sx * sy) / (n * sxx - sx * sx); a = (sy - b * sx) / n
    rms = (sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys)) / n) ** 0.5
    return a, b, rms

COMMON = {0.1, 0.05, 0.02}   # tau subset shared by Dc=100 and Dc=150

print(f"exact e0 (-4/pi) = {E0:.15f}\n")
tau0_common = {}
for dc in sorted(by_dc):
    pts = sorted(by_dc[dc])
    a_all, b_all, rms_all = fit_tau0(pts)
    common_pts = [p for p in pts if abs(p[0] - min(COMMON, key=lambda c: abs(c - p[0]))) < 1e-9 and p[0] in COMMON]
    common_pts = [p for p in pts if p[0] in (0.1, 0.05, 0.02)]
    a_c, b_c, rms_c = fit_tau0(common_pts) if common_pts else (a_all, b_all, rms_all)
    tau0_common[dc] = a_c
    maxdisc = max(d for _, _, d in pts)
    taus = ",".join(f"{t:g}" for t, _, _ in pts)
    print(f"Dc={dc:4d} taus=[{taus}]  disc_max={maxdisc:.1e}")
    print(f"        tau0(all {len(pts)}pt)={a_all:.12f} rms={rms_all:.1e} relerr={abs((a_all-E0)/E0):.3e}")
    print(f"        tau0(common 3pt)={a_c:.12f} rms={rms_c:.1e} relerr={abs((a_c-E0)/E0):.3e}")

hd = HEADLINE_DC
headline = tau0_common[hd]
rel = abs((headline - E0) / E0)
print("\n" + "=" * 64)
print(f"HEADLINE: Dc={hd}, thermodynamic limit, 3-tau tau->0 = {headline:.12f}")
print(f"  oracle -4/pi = {E0:.12f}   rel_err = {rel:.4e}   abs_err = {abs(headline-E0):.2e}")
if 100 in tau0_common:
    print(f"  dc_delta(100->150, common 3-tau) = {abs(tau0_common[hd]-tau0_common[100]):.3e}")
# 3-vs-4-tau robustness at Dc=100
if 100 in by_dc and len(by_dc[100]) >= 4:
    a4, _, _ = fit_tau0(sorted(by_dc[100]))
    a3 = tau0_common[100]
    print(f"  robustness |4tau-3tau|@Dc100 = {abs(a4-a3):.3e}  (justifies 3-tau headline)")
# Dc=200 saturation: raw energy at a shared tau vs Dc=150
if 200 in by_dc:
    for t2, e2, _ in by_dc[200]:
        match = [e for t, e, _ in by_dc[hd] if abs(t - t2) < 1e-9]
        if match:
            print(f"  Dc-saturation @tau={t2:g}: E(Dc200)={e2:.10f} vs E(Dc{hd})={match[0]:.10f} diff={abs(e2-match[0]):.2e}")

# --- free energy: LTRG's native log-Z observable (paper benchmarks delta-f) ---
FEX = f_exact(BETA)
UEX = E0 + pi / (24.0 * BETA * BETA)  # exact u(beta), CFT correction  [Analytic]
print("\n" + "=" * 64)
print(f"FREE ENERGY (native observable), beta={BETA:g}:")
print(f"  exact f(beta) = {FEX:.12f}   (= e0 - pi*T^2/24; e0{FEX-E0:+.3e})")
print(f"  exact u(beta) = {UEX:.12f}   (finite-T systematic on energy headline: {UEX-E0:+.3e})")
for dc in sorted(fby_dc):
    fpts = sorted(p for p in fby_dc[dc] if p[0] in (0.1, 0.05, 0.02))
    if len(fpts) < 2:
        continue
    fa, fb, frms = fit_tau0(fpts)
    print(f"  Dc={dc:4d} 3-tau f_tau0 = {fa:.12f}  rms={frms:.1e}  "
          f"relerr(vs f_exact)={abs((fa-FEX)/FEX):.3e}  relerr(vs e0)={abs((fa-E0)/E0):.3e}")
