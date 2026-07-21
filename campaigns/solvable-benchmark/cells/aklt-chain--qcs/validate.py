"""Bug-gate: validate the 2-qubit encoding + observables against the AKLT oracle.

Builds the EXACT AKLT state vector (PBC), embeds it into the 2-qubit-per-site
qubit space, loads it into a TensorCircuit-NG statevector circuit, and measures
energy / S^zS^z correlators / string order via the circuit-simulator API.

Two checks:
  (A) qubit-circuit measurement == qutrit-space exact value  (machine precision)
      -> proves the encoding + observable wiring is correct.
  (B) finite-L values vs oracle's infinite-chain analytic anchors (converge ~3^-L).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aklt_qcs as aq  # noqa: E402

# oracle helpers (qutrit-space ground truth); the dir is hyphenated -> add it directly.
# Portable: HARNESS_ORACLE_DIR overrides; else search known repo roots.
import os  # noqa: E402
_cands = [os.environ.get("HARNESS_ORACLE_DIR", "")] + [
    "/Users/zhou/workflow/qh-cells/aklt-chain--qcs/.knowledge/solvable/aklt-chain",
    str(Path.home() / "quantum.harness/.knowledge/solvable/aklt-chain"),
]
ORACLE_DIR = next(Path(p) for p in _cands if p and (Path(p) / "oracle.py").exists())
sys.path.insert(0, str(ORACLE_DIR))
import oracle as orc  # noqa: E402

import tensorcircuit as tc  # noqa: E402

tc.set_backend("jax")
tc.set_dtype("complex128")


def szsz_qubit(c, i, j):
    """<S^z_i S^z_j> = 1/4 <(Z_ai+Z_bi)(Z_aj+Z_bj)> on the qubit circuit."""
    ai, bi, aj, bj = 2 * i, 2 * i + 1, 2 * j, 2 * j + 1
    val = 0.0
    for p in (ai, bi):
        for q in (aj, bj):
            val += tc.backend.real(c.expectation_ps(z=[p, q]))
    return 0.25 * val


def string_qubit(c, i, j):
    """O^z_{i,j} = <S^z_i (prod_{i<k<j} e^{i pi S^z_k}) S^z_j>, e^{i pi S^z}=-Z_a Z_b."""
    ai, bi, aj, bj = 2 * i, 2 * i + 1, 2 * j, 2 * j + 1
    interior = []
    for k in range(i + 1, j):
        interior += [2 * k, 2 * k + 1]
    sign = (-1.0) ** (j - i - 1)          # one (-1) per interior site
    val = 0.0
    for p in (ai, bi):
        for q in (aj, bj):
            val += tc.backend.real(c.expectation_ps(z=[p] + interior + [q]))
    return 0.25 * sign * val


def energy_qubit(c, L, pbc=True):
    """Total energy = sum_bond <M_bond>, M_bond the 16x16 encoded bond operator."""
    M = aq.bond_operator_qubit()
    nb = L if pbc else L - 1
    e = 0.0
    for b in range(nb):
        i, j = b, (b + 1) % L
        qs = [2 * i, 2 * i + 1, 2 * j, 2 * j + 1]
        e += tc.backend.real(c.expectation((M, qs)))
    return e


def main(L=8):
    print(f"=== AKLT qcs bug-gate, L={L} (PBC statevector) ===")
    oc = orc.compute(L)

    # exact qutrit state + qubit embedding
    psi_q = aq.aklt_mps_state_qutrit(L, pbc=True)
    psi_qubit = aq.embed_qutrit_to_qubit(psi_q, L)
    print(f"embedded state norm = {np.linalg.norm(psi_qubit):.15f}  (expect 1)")

    # qutrit-space ground truth (exact, finite-L)
    Sx, Sy, Sz = orc.spin1_ops(L)
    H = orc.aklt_H(L, pbc=True)
    E_ref = np.vdot(psi_q, H @ psi_q).real
    szsz_ref = {r: np.vdot(psi_q, (Sz[0] @ Sz[r]) @ psi_q).real for r in (1, 2)}

    # circuit-simulator measurement (qubit space)
    c = tc.Circuit(2 * L, inputs=psi_qubit)
    E_tc = energy_qubit(c, L, pbc=True)
    szsz_tc = {r: szsz_qubit(c, 0, r) for r in (1, 2)}
    # string order over the longest interior available on the ring (i=0, j=L//2)
    j_str = L // 2
    string_tc = string_qubit(c, 0, j_str)
    string_ref = np.vdot(
        psi_q,
        (Sz[0] @ _string_op_qutrit(Sz, 0, j_str, L)) @ psi_q,
    ).real

    e0_tc = E_tc / L
    print("\n(A) qubit-circuit vs qutrit-exact (machine precision expected):")
    print(f"  E_total      tc={E_tc:.12f}  ref={E_ref:.12f}  |d|={abs(E_tc-E_ref):.2e}")
    print(f"  e0_per_site  tc={e0_tc:.12f}  oracle={oc['e0_per_site']:.12f}"
          f"  rel={abs(e0_tc-oc['e0_per_site'])/abs(oc['e0_per_site']):.2e}")
    for r in (1, 2):
        print(f"  szsz_r{r}      tc={szsz_tc[r]:.12f}  ref={szsz_ref[r]:.12f}"
              f"  |d|={abs(szsz_tc[r]-szsz_ref[r]):.2e}")
    print(f"  string(0,{j_str})   tc={string_tc:.12f}  ref={string_ref:.12f}"
          f"  |d|={abs(string_tc-string_ref):.2e}")

    print("\n(B) finite-L vs oracle infinite-chain anchors (converge ~3^-L):")
    for r in (1, 2):
        print(f"  szsz_r{r}      finite={szsz_ref[r]:.12f}  oracle_inf={oc[f'szsz_r{r}']:.12f}"
              f"  |d|={abs(szsz_ref[r]-oc[f'szsz_r{r}']):.2e}")
    print(f"  string       finite={string_ref:.12f}  oracle_inf={oc['string_order']:.12f}"
          f"  |d|={abs(string_ref-oc['string_order']):.2e}")

    ok = (abs(E_tc - E_ref) < 1e-9 and abs(e0_tc - oc["e0_per_site"]) < 1e-9
          and all(abs(szsz_tc[r] - szsz_ref[r]) < 1e-9 for r in (1, 2))
          and abs(string_tc - string_ref) < 1e-9)
    print(f"\nBUG-GATE {'PASS' if ok else 'FAIL'}")
    return ok


def _string_op_qutrit(Sz, i, j, L):
    """prod_{i<k<j} e^{i pi S^z_k} . S^z_j  in qutrit space (for the reference)."""
    op = np.eye(3 ** L, dtype=complex)
    for k in range(i + 1, j):
        # e^{i pi S^z} = diag(-1,1,-1) on qutrit k
        Uk = orc._site_op(np.diag([-1.0, 1.0, -1.0]).astype(complex), k, L)
        op = op @ Uk
    return op @ Sz[j]


if __name__ == "__main__":
    L = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    ok = main(L)
    sys.exit(0 if ok else 1)
