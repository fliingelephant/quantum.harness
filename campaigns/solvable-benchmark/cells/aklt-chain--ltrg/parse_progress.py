#!/usr/bin/env python3
"""Reconstruct grid rows from 'PROGRESS point' lines (timeout-safe recovery).

A run killed by the 30-min debug wall never writes its final grid.csv rows for
the in-flight cooling, but every checkpoint measurement was already printed:

PROGRESS point tau=0.05 Dc=120 beta=48 L=1073741824 energy=-0.666666680388
  szsz=-0.44444486 f=-0.666666636877 e_ab=-0.6666666667 e_ba=-0.6666666941
  chi=[60,54] maxdisc=9.005e-10 wall=204.2s

Usage: parse_progress.py <log> [<log> ...] > recovered_grid.csv
Emits the same header/columns as aklt_ltrg.jl's grid.csv.
"""
import re
import sys

PAT = re.compile(
    r"PROGRESS point tau=([0-9.e+-]+) Dc=(\d+) beta=([0-9.e+-]+) L=(\d+) "
    r"energy=([0-9.e+-]+) szsz=([0-9.e+-]+) f=([0-9.e+-]+) "
    r"e_ab=([0-9.e+-]+) e_ba=([0-9.e+-]+) chi=\[(\d+),(\d+)\] "
    r"maxdisc=([0-9.e+-]+) wall=([0-9.]+)s")

print("L,beta,tau,Dc,energy_per_site,szsz_r1,free_energy_per_site,energy_ab,energy_ba,chi_a,chi_b,max_discarded,wall_s")
seen = set()
for path in sys.argv[1:]:
    with open(path) as f:
        for line in f:
            m = PAT.search(line)
            if not m:
                continue
            tau, dc, beta, L, e, sz, fe, eab, eba, ca, cb, md, w = m.groups()
            key = (L, beta, tau, dc)
            if key in seen:            # duplicated via tee'd logs
                continue
            seen.add(key)
            print(f"{L},{beta},{tau},{dc},{e},{sz},{fe},{eab},{eba},{ca},{cb},{md},{w}")
