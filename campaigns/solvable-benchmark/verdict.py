#!/usr/bin/env python3
"""Synthesize the 70-cell solvable-benchmark matrix: MATRIX.md + verdict.json.

Reads cells/*/result.json (tolerates legacy `status_runtime` and new `status`),
joins recorded slurm job ids against the account-wide sacct sweep for the
authoritative core·h + partition split, prices CNY at the profile's Low tier.
"""
import json, glob, re, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = ["tfim-chain", "ising-2d-onsager", "toric-code", "aklt-chain",
          "hubbard-1d-lieb-wu", "lmg", "kicked-ising-floquet"]
METHODS = ["ed", "mps", "peps", "ltrg", "mcrg", "qmc", "vmc", "mf", "polyopt", "qcs"]
GLYPH = {"COMPLETED": "✓", "UNSUITABLE": "∅", "FAILED": "✗"}
CNY_PER_CORE_H = 0.02  # hpc2 profile: Low tier (plain-u partitions); r/debug assumed same

# Frontier-row rel_err overrides where the honest frontier ROW differs from the numeric-max row
ERR_OVERRIDE = {"toric-code--vmc": 3.53e-2, "lmg--polyopt": 1.3714e-11,
                "hubbard-1d-lieb-wu--polyopt": 2.49,
                # displayed frontier is the exact L=inf row, not the finite-L cross-check the numeric max picks
                "kicked-ising-floquet--mps": 1.38e-15}

def row_rel_named(r):
    """(max rel_err, observable name) in a run row — worst observable; legacy rows nest under obs dicts."""
    vals = []
    def rec(o, name):
        if isinstance(o, dict):
            nm = o.get("name") or o.get("observable") or name
            for k, v in o.items():
                if str(k) == "rel_err":
                    for x in (v if isinstance(v, list) else [v]):
                        if isinstance(x, (int, float)): vals.append((abs(x), str(nm) if nm else None))
                else: rec(v, nm)
        elif isinstance(o, list):
            for v in o: rec(v, name)
    rec(r, None)
    return max(vals) if vals else (None, None)

def row_rel(r):
    return row_rel_named(r)[0]

def fnum(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0

# --- sacct sweep: jobid -> (partition, cpu_s), array tasks keyed by base id too
sweep = {}
sweep_arrays = defaultdict(list)
for line in open(os.path.join(HERE, "sacct_sweep_2026-07-23.txt")):
    f = line.rstrip("\n").split("|")
    if len(f) < 5 or not f[0]: continue
    jid, part, cpu = f[0], f[2], int(f[4])
    sweep[jid] = (part, cpu)
    m = re.match(r"(\d+)_", jid)   # plain and bracketed ([1-48]) array forms
    if m: sweep_arrays[m.group(1)].append((part, cpu))

def sweep_lookup(tok):
    """One recorded job token -> list of (partition, cpu_s); '' if unknown."""
    tok = str(tok).strip()
    if tok in sweep: return [sweep[tok]]
    if tok in sweep_arrays: return sweep_arrays[tok]
    return []

cells = {}
campaign_jobs = {}          # jobid-token -> set of cells claiming it
for p in sorted(glob.glob(os.path.join(HERE, "cells/*/result.json"))):
    cell = p.split("/")[-2]
    d = json.load(open(p))
    status = d.get("status") or d.get("status_runtime") or "?"
    runs = d.get("runs", [])
    sizes = [(fnum(r.get("size")), str(r.get("size")), r) for r in runs]
    # numeric max when sizes parse; else an explicit L=inf/thermodynamic row; else the final run
    inf_rows = [(s, r) for _, s, r in sizes if re.search(r"thermodynamic|L\s*(->|=)\s*inf", s, re.I)]
    if not sizes: frontier, f_row = None, None
    elif max(sizes, key=lambda t: t[0])[0] > 0:
        mxv = max(t[0] for t in sizes)
        cand = [t for t in sizes if t[0] == mxv]   # ties: raw run row may shadow the analysis row
        _, frontier, f_row = next((t for t in cand if row_rel(t[2]) is not None), cand[0])
    else:
        frontier, f_row = inf_rows[-1] if inf_rows else (sizes[-1][1], sizes[-1][2])
    rel = [fnum(r.get("rel_err")) for r in runs if r.get("rel_err") is not None]
    # collect every slurm job token anywhere in the record
    toks = set()
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if "slurm" in str(k).lower() or str(k).lower() in ("job", "jobid", "job_id"):
                    for t in re.split(r"[+,\s]+", str(v)):
                        if re.match(r"^10\d{6}(_\d+)?$", t): toks.add(t)
                walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(d)
    for t in toks: campaign_jobs.setdefault(t, set()).add(cell)
    frel, fobs = row_rel_named(f_row) if f_row else (None, None)
    pts = sorted({(t[0], row_rel(t[2])) for t in sizes if t[0] > 0 and row_rel(t[2]) is not None})
    uns = d.get("unsuitable") if isinstance(d.get("unsuitable"), dict) else {}
    cells[cell] = {"status": status, "frontier": frontier,
                   "frontier_rel_err": ERR_OVERRIDE.get(cell, frel),
                   "frontier_observable": fobs,
                   "points": [[s, e] for s, e in pts],
                   "why": (uns.get("quote") or "")[:200], "card_ref": uns.get("card_ref"),
                   "best_rel_err": min(rel) if rel else None,
                   "n_runs": len(runs), "jobs": sorted(toks),
                   "stop": (d.get("stop_reason") or "").strip()}

# --- authoritative spend: dedupe job ids globally, expand arrays via sweep
part_cpu = defaultdict(int); matched = set(); unmatched = []
for tok in campaign_jobs:
    base = tok.split("_")[0]
    if base in matched: continue
    hits = sweep_lookup(base) or sweep_lookup(tok)
    if hits:
        matched.add(base)
        for part, cpu in hits: part_cpu[part] += cpu
    else:
        unmatched.append(tok)
total_core_h = sum(part_cpu.values()) / 3600
cny = total_core_h * CNY_PER_CORE_H

# --- MATRIX.md
short = {"tfim-chain": "tfim", "ising-2d-onsager": "onsager", "toric-code": "toric",
         "aklt-chain": "aklt", "hubbard-1d-lieb-wu": "hubbard", "lmg": "lmg",
         "kicked-ising-floquet": "kicked"}
UNIT = {"tfim-chain": "L sites", "ising-2d-onsager": "L (L×L)", "toric-code": "L (L×L, 2L² qubits)",
        "aklt-chain": "L sites", "hubbard-1d-lieb-wu": "L sites", "lmg": "N spins",
        "kicked-ising-floquet": "L qubits"}
# Uniform-unit display overrides: qubit/mode counts -> linear L / sites; string labels -> L;
# lmg--polyopt: rigorous frontier N=1e11 (its 1e12 rows are residual-saturated, non-rigorous).
SIZE_OVERRIDE = {
    "toric-code--ed": "5", "toric-code--ltrg": "28", "toric-code--vmc": "5",
    "toric-code--mf": "88000", "toric-code--peps": "∞",
    "aklt-chain--mps": "∞", "aklt-chain--peps": "∞", "aklt-chain--ltrg": "1073741824",
    "hubbard-1d-lieb-wu--polyopt": "16384", "hubbard-1d-lieb-wu--ltrg": "8192",
    "kicked-ising-floquet--mps": "∞", "kicked-ising-floquet--peps": "∞ (t=11)",
    "lmg--polyopt": "100000000000",
}
L = ["# Solvable-Benchmark Campaign — Final Matrix (70 cells)", "",
     "Status: ✓ COMPLETED · ∅ UNSUITABLE (method cannot express the observable/model) · ✗ FAILED (software route broke)", "",
     "| model \\ method | " + " | ".join(METHODS) + " |",
     "|---|" + "---|" * len(METHODS)]
for m in MODELS:
    row = [f"**{short[m]}** ({UNIT[m]})"]
    for meth in METHODS:
        name = f"{m}--{meth}"; c = cells.get(name)
        disp = SIZE_OVERRIDE.get(name, c["frontier"]) if c else None
        err = c.get("frontier_rel_err") if c else None
        tail = f" · {err:.0e}" if err is not None and c["status"] == "COMPLETED" else ""
        row.append(f"{GLYPH.get(c['status'],'?')} {disp}{tail}" if c and disp else GLYPH.get(c["status"], "?") if c else "—")
    L.append("| " + " | ".join(row) + " |")
st = defaultdict(int)
for c in cells.values(): st[c["status"]] += 1
L += ["", f"**{len(cells)} cells:** " + ", ".join(f"{v} {k}" for k, v in sorted(st.items())), "",
      "## Spend (sacct-joined, deduped job ids)", "",
      "| partition | core·h |", "|---|---|"]
for p, s in sorted(part_cpu.items(), key=lambda kv: -kv[1]):
    L.append(f"| {p} | {s/3600:.1f} |")
L += [f"| **TOTAL** | **{total_core_h:.1f}** |", "",
      f"**≈ {cny:.2f} CNY** at the Low-tier rate {CNY_PER_CORE_H} CNY/core·h "
      "(plain-u partitions; r-pool and debug priced at the same rate — profile lists no separate multiplier).", ""]
if unmatched:
    L += [f"Unmatched job tokens (recorded but outside the sweep window/format): {', '.join(sorted(unmatched))}", ""]
L += ["## Per-cell frontiers", "", "| cell | status | frontier | best rel_err | runs |", "|---|---|---|---|---|"]
for name in sorted(cells):
    c = cells[name]
    be = f"{c['best_rel_err']:.2e}" if c["best_rel_err"] is not None else "—"
    L.append(f"| {name} | {c['status']} | {c['frontier'] or '—'} | {be} | {c['n_runs']} |")
L += ["", "## Residuals (disclosed, non-blocking)", "",
      "- toric-code--mf submitted via raw sbatch (jobs ran on hpc2, physics audited; submission path bypassed harness_slurm.sh — logged deviation, re-run declined as unnecessary spend).",
      "- 2 FAILED cells (hubbard-1d-lieb-wu--vmc, ising-2d-onsager--qcs): software route genuinely broke; recorded as the benchmark answer.",
      "- Queue-access-capped frontiers (aklt-chain--vmc, aklt-chain--mf): method had headroom; scheduler never granted larger allocations (cancelled-at-0s evidence in records).",
      "- Full deviation ledger: deviations.jsonl (114 entries)."]
open(os.path.join(HERE, "MATRIX.md"), "w").write("\n".join(L) + "\n")
json.dump({"cells": cells, "spend_core_h": round(total_core_h, 2),
           "spend_by_partition": {p: round(s/3600, 2) for p, s in part_cpu.items()},
           "cny_low_tier": round(cny, 2), "statuses": dict(st)},
          open(os.path.join(HERE, "verdict.json"), "w"), indent=1)

# --- site data file (single source of truth for the website benchmark views)
site_entries = []
for name in sorted(cells):
    model, method = name.rsplit("--", 1)
    c = cells[name]
    e = {"campaign": "solvable-frontier", "model": model, "method": method, "status": c["status"]}
    if c["status"] in ("COMPLETED", "FAILED"):
        e.update({"size": SIZE_OVERRIDE.get(name, c["frontier"]), "size_unit": UNIT[model],
                  "rel_err": c["frontier_rel_err"], "observable": c["frontier_observable"],
                  "points": c["points"]})
    if c["status"] == "UNSUITABLE":
        e.update({"why": c["why"], "card_ref": c["card_ref"]})
    site_entries.append(e)
json.dump({"campaigns": {"solvable-frontier": {
              "date": "2026-07",
              "definition": ("largest size each method reached within 100 CPU core-hours per run; "
                            "relative error vs the exact solution at that size"),
              "bars": {"deterministic": 1e-8, "variational": 1e-3, "stochastic": "2sigma"},
              "provenance": "fliingelephant/quantum.harness campaign/solvable-benchmark"}},
           "entries": site_entries},
          open(os.path.join(HERE, "site_benchmarks.json"), "w"), indent=1)
print(f"site_benchmarks.json: {len(site_entries)} entries")
print(f"cells={len(cells)} statuses={dict(st)} total={total_core_h:.1f} core_h ≈ {cny:.2f} CNY; unmatched={len(unmatched)}")
