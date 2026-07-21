#!/usr/bin/env python3
"""kicked-ising-floquet x mcrg — scope gate (UNSUITABLE).

Reproduces the oracle's scored observables and prints the ruling: the
kicked-Ising Floquet oracle scores ONLY the disorder-averaged spectral form
factor K(t) = <|tr U_F^t|^2>_h, which is disjoint from MCRG's output space
{renormalized couplings K', critical exponents from RG-Jacobian eigenvalues}.

No compute is submitted; this is a pure scope determination. Run:

    cd .knowledge/solvable && uv run python \
        ../../campaigns/solvable-benchmark/cells/kicked-ising-floquet--mcrg/scope_gate.py
"""
import sys
from pathlib import Path

# Import the cell's oracle (expects CWD = .knowledge/solvable, per brief).
ORACLE_DIR = Path(__file__).resolve().parents[4] / ".knowledge" / "solvable" / "kicked-ising-floquet"
sys.path.insert(0, str(ORACLE_DIR.parent))
sys.path.insert(0, str(ORACLE_DIR))
import importlib.util

spec = importlib.util.spec_from_file_location("ki_oracle", ORACLE_DIR / "oracle.py")
ki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ki)

# --- 1. The only observables the oracle scores -----------------------------
out = ki.compute(L=8, nreal=48, tmax=5, seed=7)
print("== oracle-scored quantities (L=8, nreal=48, tmax=5, seed=7) ==")
for k, v in out.items():
    print(f"  {k:22s} = {v:.6g}")
print()
print("  twoway_UF_residual : code-correctness anchor (two U_F assemblies")
print("                       agree to 1e-12), NOT a physics observable.")
print("  sff_selfdual_t{1..5}, sff_control_t{1..5} : the disorder-averaged")
print("                       spectral form factor K(t) = <|tr U_F^t|^2>_h.")
print("  -> the ONLY scored physics observable is the SFF K(t).")
print()

# --- 2. MCRG output space (from the method card) ---------------------------
print("== MCRG output space (skills/method-mcrg/SKILL.md) ==")
print("  { renormalized couplings K'_a = -J_min,a ;")
print("    critical exponents y = ln(lambda)/ln(b) from RG-Jacobian dK'/dK }")
print("  SKILL.md:68  'MCRG fits only when the target is critical-point data")
print("               (exponents or renormalized couplings), or a quantum")
print("               model mapped to classical.'")
print()

# --- 3. Ruling -------------------------------------------------------------
print("== RULING: UNSUITABLE (observable-inexpressibility) ==")
print("  K(t) is a spectral-statistics observable: the disorder-averaged")
print("  squared trace of the t-th power of a UNITARY Floquet operator U_F")
print("  (a two-point correlation of the quasi-energy/eigenphase spectrum;")
print("  ORACLE.md:13,15,19). It is neither a renormalized coupling nor a")
print("  critical exponent -> disjoint from MCRG's output space -> no")
print("  (value, oracle, rel_err) triple exists. Gate fires; no compute.")
print()
print("  The self-dual point |J|=|b|=pi/4 has RG structure in the (J,b)")
print("  plane, but the oracle scores NONE of it (no exponent, no coupling)")
print("  -- only K(t). The tfim-chain--mcrg quantum->classical rescue")
print("  (Suzuki-Trotter -> 2D classical Ising, an EQUILIBRIUM Boltzmann")
print("  weight e^{-H} with a critical fixed point) does NOT transfer: the")
print("  Floquet SFF is a REAL-TIME unitary-contour object (BKP space")
print("  transfer matrix is unitary, not a positive e^{-H} to Monte-Carlo")
print("  sample), so SKILL.md:68's classical-lattice clause is unmet.")
