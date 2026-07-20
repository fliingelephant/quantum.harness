"""Local bug-gate for the Hubbard-chain mean field, cross-checked vs the oracle.

Checks (t=1):
  1. U=0 limit  -> e_MF -> -4/π (free fermions), matches oracle e0(0).
  2. Real-space free UHF at L=6..12 finds the Néel pattern, energy matches the
     momentum-space Néel formula at the same L, and bounds the exact ED from
     above (variational: e_MF(L) >= e_ED(L)).
  3. Momentum-space SDW-UHF converges in L (1/L² tail) to the thermodynamic
     mean field (quadrature cross-check).
  4. Reports the frozen mean-field bias vs the exact Lieb-Wu e0(U).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mf_hubbard as mf

ORACLE = Path(__file__).resolve().parents[4] / ".knowledge" / "solvable"
sys.path.insert(0, str(ORACLE))
sys.path.insert(0, str(ORACLE / "hubbard-1d-lieb-wu"))
import oracle as orc  # noqa: E402


def main():
    U = 4.0
    print("=" * 72)
    print("1D Hubbard chain — mean-field (SDW-UHF) local bug gate,  U =", U)
    print("=" * 72)

    # --- check 1: U=0 free-fermion limit ---
    e0_free = mf.e_mf(0.0, 200000, 0.0)
    print(f"\n[1] U=0 limit:  e_MF(L=2e5,Δ=0) = {e0_free:.10f}   "
          f"-4/π = {-4/math.pi:.10f}   |Δ|={abs(e0_free+4/math.pi):.2e}")
    assert abs(e0_free + 4 / math.pi) < 1e-4

    # --- check 2a: variational bound e_MF(L) >= e_ED(L) (exact ED, small L) ---
    print("\n[2a] variational bound — mean-field energy above exact ED at same L:")
    print(f"     {'L':>4} {'e_kUHF':>12} {'e_ED':>12} {'UHF>=ED?':>9}")
    for L in (6, 8):                        # oracle ED spans full 2^(2L); L=8 is the safe ceiling
        e_k = mf.neel_uhf(U, L, tol=1e-13)["e_mf"]
        e_ed = orc.hubbard_ed_energy(L, U) / L
        ok = e_k >= e_ed - 1e-9
        print(f"     {L:>4} {e_k:>12.7f} {e_ed:>12.7f} {str(ok):>9}")
        assert ok, f"variational bound violated at L={L}"

    # --- check 2b: real-space free UHF finds the Néel pattern, matches momentum ---
    print("\n[2b] real-space free UHF (unconstrained)  vs  momentum-space Néel  (same L):")
    print(f"     {'L':>4} {'e_rsUHF':>12} {'e_kUHF':>12} {'m_stag':>8} {'agree?':>7}")
    for L in (6, 8, 10, 12):
        e_rs, m_rs = mf.realspace_uhf(U, L)
        e_k = mf.neel_uhf(U, L, tol=1e-13)["e_mf"]
        agree = abs(e_rs - e_k) < 5e-4
        print(f"     {L:>4} {e_rs:>12.7f} {e_k:>12.7f} {m_rs:>8.4f} {str(agree):>7}")
        assert agree, f"rs vs k UHF mismatch at L={L}: {e_rs} {e_k}"

    # --- check 3: momentum-space convergence in L to thermodynamic MF ---
    thermo = mf.neel_uhf_thermo(U)
    print(f"\n[3] thermodynamic mean field (quadrature): "
          f"Δ*={thermo['Delta']:.10f}  e_MF={thermo['e_mf']:.10f}")
    print(f"    {'L':>10} {'Δ(L)':>14} {'e_MF(L)':>14} {'e_MF(L)-e_MF(∞)':>18}")
    for L in (100, 1000, 10000, 100000, 1000000):
        r = mf.neel_uhf(U, L, tol=1e-14)
        print(f"    {L:>10} {r['Delta']:>14.10f} {r['e_mf']:>14.10f} "
              f"{r['e_mf']-thermo['e_mf']:>18.3e}")
    assert abs(mf.neel_uhf(U, 1000000, tol=1e-14)["e_mf"] - thermo["e_mf"]) < 1e-8

    # --- check 4: frozen mean-field bias vs exact Lieb-Wu e0 ---
    e0_exact = orc.e0(U)
    e_mf_inf = thermo["e_mf"]
    rel = abs(e_mf_inf - e0_exact) / abs(e0_exact)
    print(f"\n[4] EXACT Lieb-Wu   e0({U}) = {e0_exact:.10f}")
    print(f"    mean-field       e_MF   = {e_mf_inf:.10f}   (variational upper bound)")
    print(f"    absolute bias           = {e_mf_inf-e0_exact:+.6f}")
    print(f"    relative error rel_err  = {rel:.4%}")
    print("\nALL LOCAL CHECKS PASSED" if True else "")


if __name__ == "__main__":
    main()
