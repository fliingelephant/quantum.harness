#!/usr/bin/env python3
"""Aggregate SSE-QMC LMG results vs the exact oracle.

Reads one or more Carlo *.results.json files (each holds tasks with :Energy =
E_sse/spin). Applies the exact constant correction  e0 = E_sse - J/(4N)  (the
bond decomposition adds a system constant +J/4; see LMGSSE.jl), queries the
oracle for the finite-N reference e0_per_spin, and reports rel_err. When several
files give the SAME (N,beta) (independent seeds = a wide array), it combines them
by inverse-variance weighting.

Usage: aggregate.py <results.json> [<results.json> ...]
"""
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ORACLE_DIR = "/Users/zhou/workflow/qh-cells/lmg--qmc/.knowledge/solvable"


def oracle_e0(N, h=0.5, J=1.0):
    out = subprocess.run(
        ["uv", "run", "python", "lmg/oracle.py", "--N", str(N), "--h", str(h), "--J", str(J)],
        cwd=ORACLE_DIR, capture_output=True, text=True,
    ).stdout
    for line in out.splitlines():
        if "e0_per_spin" in line:
            return float(line.split()[2])
    raise RuntimeError(f"oracle failed for N={N}:\n{out}")


def main(paths):
    # group (N, beta) -> list of (E_sse, err, sign, nops)
    groups = defaultdict(list)
    J = None
    for p in paths:
        d = json.load(open(p))
        for t in d:
            par, res = t["parameters"], t["results"]
            N = int(par["N"]); beta = round(1 / par["T"], 3); J = par["J"]
            if "Energy" not in res or res["Energy"].get("mean") is None:
                print(f"# skip N={N} beta={beta}: no Energy bins (task never ran)")
                continue
            E = res["Energy"]["mean"]; Eerr = res["Energy"]["error"]
            S = res["Sign"]["mean"]; nops = res["OperatorCount"]["mean"]
            groups[(N, beta)].append((E, Eerr, S, nops))

    rows = []
    for (N, beta), samples in sorted(groups.items()):
        # inverse-variance combine of independent E_sse estimates
        num = sum(E / err**2 for E, err, _, _ in samples if err > 0)
        den = sum(1 / err**2 for _, err, _, _ in samples if err > 0)
        E = num / den
        Eerr = den ** -0.5
        sign = sum(s for _, _, s, _ in samples) / len(samples)
        nops = sum(n for _, _, _, n in samples) / len(samples)
        e0 = E - J / (4 * N)
        orc = oracle_e0(N)
        rel = abs(e0 - orc) / abs(orc)
        rows.append(dict(N=N, beta=beta, nseed=len(samples), sign=sign,
                         e0=e0, err=Eerr, oracle=orc, rel_err=rel, nops=nops))

    hdr = f"{'N':>8}{'beta':>6}{'nseed':>6}{'Sign':>6}{'e0_qmc':>12}{'err':>10}{'oracle':>12}{'rel_err':>10}{'<n>':>10}"
    print(hdr)
    for r in rows:
        print(f"{r['N']:>8}{r['beta']:>6.0f}{r['nseed']:>6}{r['sign']:>6.2f}"
              f"{r['e0']:>12.6f}{r['err']:>10.2e}{r['oracle']:>12.6f}"
              f"{r['rel_err']:>10.2e}{r['nops']:>10.0f}")
    print()
    print(json.dumps(rows, indent=2))
    return rows


if __name__ == "__main__":
    main(sys.argv[1:])
