"""Reconstruct a correct grid.csv from LTRG frontier PROGRESS-point log lines.

Robust to the cosmetic grid.csv beta-column mislabel in early runs: the
'PROGRESS point ...' lines carry the true (tau, Dc, beta, L, energy, ...).
Usage: python parse_progress.py progress.log [progress2.log ...] > grid.csv
"""
import re
import sys

HDR = "L,beta,t,U,mu,tau,Dc,energy_per_site,density,energy_ab,energy_ba,chi_a,chi_b,max_discarded,wall_s"
PT = re.compile(
    r"PROGRESS point tau=(?P<tau>[-\d.eE+]+) Dc=(?P<Dc>\d+) beta=(?P<beta>[-\d.eE+]+) "
    r"L=(?P<L>\d+) energy=(?P<energy>[-\d.eE+]+) density=(?P<density>[-\d.eE+]+) "
    r"e_ab=(?P<e_ab>[-\d.eE+]+) e_ba=(?P<e_ba>[-\d.eE+]+) chi=\[(?P<chi_a>\d+),(?P<chi_b>\d+)\] "
    r"maxdisc=(?P<md>[-\d.eE+]+) wall=(?P<wall>[-\d.eE+]+)s"
)
START = re.compile(r"method=ltrg-frontier .* t=(?P<t>[-\d.eE+]+) U=(?P<U>[-\d.eE+]+) mu=(?P<mu>[-\d.eE+]+)")


def main():
    t = U = mu = None
    rows = []
    seen = set()
    for path in sys.argv[1:]:
        with open(path) as f:
            for line in f:
                m = START.search(line)
                if m:
                    t, U, mu = m["t"], m["U"], m["mu"]
                m = PT.search(line)
                if m:
                    key = (m["L"], m["beta"], m["tau"], m["Dc"])
                    if key in seen:
                        continue
                    seen.add(key)
                    rows.append(m)
    print(HDR)
    for m in rows:
        print(f"{m['L']},{m['beta']},{t},{U},{mu},{m['tau']},{m['Dc']},{m['energy']},"
              f"{m['density']},{m['e_ab']},{m['e_ba']},{m['chi_a']},{m['chi_b']},{m['md']},{m['wall']}")


if __name__ == "__main__":
    main()
