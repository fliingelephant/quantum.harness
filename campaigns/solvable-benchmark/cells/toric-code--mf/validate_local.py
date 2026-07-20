"""Local validation gate for the toric-code mean-field solver.

Checks, in order of what they protect:
  1. EXACT oracle anchor: the oracle's own sparse -sum A -sum B at L=2 has ground
     energy -8  => e0_exact = -1  (independent of our MF code).
  2. STENCIL == INDEX energy for a RANDOM non-uniform state: proves the np.roll
     star/plaquette formulas match the oracle (site,direction) indexing exactly
     -- the load-bearing correctness check for the large-L engine.
  3. MULTI-START global minimum: many unbiased random product-state starts at
     L=2,3,4 never go below e0 = -1/2  => -1/2 is the global product-state min
     (confirms the AM-GM bound), so the MF value is not a local-min artefact.
  4. SIZE INDEPENDENCE: e0 = -1/2 to machine precision for L = 2..16.
  5. VARIATIONAL bound: e0_MF = -1/2 >= e0_exact = -1.
"""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mf_toric as mf

# oracle (exact) hamiltonian for the independent anchor
ORACLE = Path(__file__).resolve().parents[4] / ".knowledge" / "solvable"
sys.path.insert(0, str(ORACLE))
sys.path.insert(0, str(ORACLE / "toric-code"))


def stencil_to_flat(xh, xv, L):
    """Map LxL stencil sublattices to the oracle's flat edge array (len 2L^2)."""
    flat = np.empty(2 * L * L)
    for y in range(L):
        for x in range(L):
            flat[mf.edge_index(x, y, 0, L)] = xh[y, x]
            flat[mf.edge_index(x, y, 1, L)] = xv[y, x]
    return flat


def check_exact_anchor():
    import importlib.util
    spec = importlib.util.spec_from_file_location("tc_oracle", ORACLE / "toric-code" / "oracle.py")
    oc = importlib.util.module_from_spec(spec); spec.loader.exec_module(oc)
    from _lib import ed
    H = oc._ed_hamiltonian(2)           # sparse -sum A_v - sum B_p, 8 qubits
    evals = np.linalg.eigvalsh(H.toarray())
    e_ground = float(evals[0])
    e0 = e_ground / 8
    ok = abs(e0 - mf.E0_EXACT) < 1e-10 and ed.ground_states(H) == 4
    print(f"[1] exact anchor L=2: E_ground={e_ground:.10f}  e0={e0:+.10f}  "
          f"gsd={ed.ground_states(H)}  (oracle e0_exact={mf.E0_EXACT})  -> {'OK' if ok else 'FAIL'}")
    return ok


def check_stencil_matches_index():
    ok_all = True
    for L in (2, 3, 4, 5):
        rng = np.random.default_rng(L)
        xh = rng.uniform(-1, 1, (L, L)); xv = rng.uniform(-1, 1, (L, L))
        zh = rng.uniform(-1, 1, (L, L)); zv = rng.uniform(-1, 1, (L, L))
        # stencil energy
        e_sten = -mf._star_prod(xh, xv).sum() - mf._plaq_prod(zh, zv).sum()
        # index energy on the same physical state
        xflat = stencil_to_flat(xh, xv, L)
        zflat = stencil_to_flat(zh, zv, L)
        stars, plaqs = mf.build_groups(L)
        e_idx = mf.energy_index(xflat, zflat, stars, plaqs)
        d = abs(e_sten - e_idx)
        ok = d < 1e-10
        ok_all &= ok
        print(f"[2] stencil==index L={L}: E_sten={e_sten:+.8f}  E_idx={e_idx:+.8f}  "
              f"|d|={d:.2e}  -> {'OK' if ok else 'FAIL'}")
    return ok_all


def check_global_minimum():
    ok_all = True
    for L in (2, 3, 4):
        emins = []
        for seed in range(200):
            r = mf.scf_index(L, iters=3000, tol=1e-14, seed=seed, x_bias=0.0)
            emins.append(r["e0"])
        emin = min(emins); emax = max(emins)
        # nothing below -1/2 (up to fp slack); best start reaches -1/2
        ok = (emin > mf.E0_MF - 1e-9) and (min(abs(e - mf.E0_MF) for e in emins) < 1e-9)
        ok_all &= ok
        print(f"[3] global-min L={L}: over 200 starts  e0 in [{emin:+.10f}, {emax:+.10f}]  "
              f"best-|e0-(-0.5)|={min(abs(e-mf.E0_MF) for e in emins):.2e}  "
              f"(no start below -1/2) -> {'OK' if ok else 'FAIL'}")
    return ok_all


def check_size_independence():
    ok_all = True
    rows = []
    for L in range(2, 17):
        r = mf.scf_stencil(L, iters=3000, tol=1e-14, seed=1, x_bias=0.9)
        d = abs(r["e0"] - mf.E0_MF)
        ok = d < 1e-12
        ok_all &= ok
        rows.append(f"L={L:2d}(n={2*L*L:4d}) e0={r['e0']:+.12f}")
    print(f"[4] size-independence L=2..16: all e0=-1/2 to <1e-12 -> {'OK' if ok_all else 'FAIL'}")
    print("     " + " | ".join(rows[:5]) + " ...")
    return ok_all


def check_variational():
    r = mf.scf_stencil(6, iters=3000, tol=1e-14, seed=1)
    ok = r["e0"] >= mf.E0_EXACT - 1e-12
    print(f"[5] variational bound: e0_MF={r['e0']:+.6f} >= e0_exact={mf.E0_EXACT}  "
          f"-> {'OK' if ok else 'FAIL'}")
    return ok


if __name__ == "__main__":
    checks = [check_exact_anchor, check_stencil_matches_index, check_global_minimum,
              check_size_independence, check_variational]
    results = [c() for c in checks]
    print("\n" + ("ALL VALIDATION CHECKS PASSED" if all(results)
                  else "SOME CHECKS FAILED: " + str([c.__name__ for c, r in zip(checks, results) if not r])))
    sys.exit(0 if all(results) else 1)
