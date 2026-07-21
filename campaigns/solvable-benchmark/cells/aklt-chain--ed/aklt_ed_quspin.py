#!/usr/bin/env python3
"""AKLT spin-1 chain ED via QuSpin.

    H = sum_i [ S_i . S_{i+1} + 1/3 (S_i . S_{i+1})^2 ],  PBC, spin-1 (d=3), J=1.

The exact VBS ground state gives e0_per_site = -2/3 for EVERY L (frustration-
free), so the benchmark observable is e0_per_site vs the oracle -2/3; rel_err
measures the Lanczos solver's accuracy, and the deliverable is the largest L
reachable under the compute caps.  Bonus observable: szsz_r1 = <S^z_i S^z_{i+1}>
via the fully-symmetric operator (1/L) sum_i S^z_i S^z_{i+1} (-> -4/9 as L->inf).

Route (method-ed): XDiag has no spin-1 block, so QuSpin is the sanctioned tool.
Matrix-free Lanczos: quantum_LinearOperator recomputes the matvec (memory =
basis arrays + O(ncv) Lanczos vectors), avoiding a hundreds-of-GB sparse matrix.

Symmetry inventory (all exact symmetries of the AKLT PBC ring; the unique GS is
Sz=0, k=0, parity +1, spin-flip +1):
  Nup=L      -> total S^z = 0 sector (spin-1: local n in {0,1,2}, Sz=n-1)
  kblock=0   -> translation, zero momentum
  pblock=+1  -> reflection parity
  zblock=+1  -> global spin inversion S^z -> -S^z   (optional; see SECTORS)

Usage: aklt_ed_quspin.py L OUTPUT [MODE=solve|probe] [SECTORS=full|kp|k|none] [REPS=3]
  MODE=probe  : basis build + matvec-rate + Hermiticity only (no eigensolve).
  SECTORS     : full = k0,p+1,z+1 ; kp = k0,p+1 ; k = k0 ; none = Sz=0 only.
"""
import os
import sys
import time

import numpy as np

L = int(sys.argv[1])
OUTPUT = sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else "solve"
SECTORS = sys.argv[4] if len(sys.argv) > 4 else "full"
REPS = int(sys.argv[5]) if len(sys.argv) > 5 else 3
J = 1.0
EIGSH_TOL = 1.0e-12
EIGSH_MAXITER = 5000

assert L >= 4, "L >= 4"
assert MODE in ("solve", "probe")
assert SECTORS in ("full", "kp", "k", "none")


def log(msg):
    print(f"PROGRESS t={time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}", flush=True)


def central_trinomial(L):
    """Coefficient of x^L in (1+x+x^2)^L = # spin-1 states with total Sz=0."""
    coeffs = np.array([1], dtype=object)
    base = np.array([1, 1, 1], dtype=object)
    for _ in range(L):
        coeffs = np.convolve(coeffs, base)
    return int(coeffs[L])


log(f"stage=setup L={L} J={J} boundary=PBC mode={MODE} sectors={SECTORS} "
    f"omp={os.environ.get('OMP_NUM_THREADS', '?')}")

from quspin.basis import spin_basis_1d               # noqa: E402
from quspin.operators import hamiltonian              # noqa: E402

# --- basis: Sz=0 always; spatial symmetries per SECTORS ----------------------
kw = dict(S="1", Nup=L, pauli=False)
if SECTORS in ("full", "kp", "k"):
    kw["kblock"] = 0
if SECTORS in ("full", "kp"):
    kw["pblock"] = 1
if SECTORS == "full":
    kw["zblock"] = 1

t0 = time.time()
basis = spin_basis_1d(L, **kw)
basis_build_s = time.time() - t0
Ns = basis.Ns
T = central_trinomial(L)
# |G| = translation(L) x parity(2) x spinflip(2), whichever are on
G = 1
if "kblock" in kw:
    G *= L
if "pblock" in kw:
    G *= 2
if "zblock" in kw:
    G *= 2
approx = T / G
log(f"stage=dimension Ns={Ns} Sz0_sector_T(L)={T} group_order={G} "
    f"approx_T/|G|={approx:.6g} ratio={Ns/approx:.4f} basis_build_s={basis_build_s:.6g}")

# --- operator list: bilinear + 1/3 * biquadratic, per bond (PBC) -------------
def bond_static(L):
    zz = [[1.0, i, (i + 1) % L] for i in range(L)]
    pm = [[0.5, i, (i + 1) % L] for i in range(L)]           # 1/2 (S+S- + S-S+)
    static = [["zz", zz], ["+-", pm], ["-+", pm]]
    c = 1.0 / 3.0
    b1 = [[c * 1.0, i, i, (i + 1) % L, (i + 1) % L] for i in range(L)]     # Sz^2 Sz^2
    b2 = [[c * 0.5, i, i, (i + 1) % L, (i + 1) % L] for i in range(L)]     # cross 1/2
    b3 = [[c * 0.25, i, i, (i + 1) % L, (i + 1) % L] for i in range(L)]    # ladder^2 1/4
    static += [["zzzz", b1]]
    static += [["z+z-", b2], ["+z-z", b2], ["z-z+", b2], ["-z+z", b2]]
    static += [["++--", b3], ["--++", b3], ["+--+", b3], ["-++-", b3]]
    return static


static = bond_static(L)
do_checks = L <= 12                                          # full checks cheap only at small L
t0 = time.time()
H = hamiltonian(static, [], basis=basis, dtype=np.float64,
                check_symm=do_checks, check_herm=do_checks, check_pcon=do_checks)
matrix_build_s = time.time() - t0
Hcsr = H.tocsr()
nnz = int(Hcsr.nnz)
mat_gb = (nnz * (8 + 4) + (Ns + 1) * 4) / 2**30                 # CSR: data f64 + indices i32
log(f"stage=operator term_count={len(static)}x L representation=stored_csr nnz={nnz} "
    f"nnz_per_row={nnz / max(Ns, 1):.1f} matrix_gb={mat_gb:.3f} matrix_build_s={matrix_build_s:.6g} "
    f"construction_checks={do_checks}")

# --- matvec rate + Hermiticity spot-check (fast stored SpMV) ------------------
rng = np.random.default_rng(7)
v = rng.standard_normal(Ns); v /= np.linalg.norm(v)
u = rng.standard_normal(Ns); u /= np.linalg.norm(u)
_ = H.dot(v)                                                 # warm-up
_times = []
for _ in range(REPS):
    t0 = time.time(); Hv = H.dot(v); _times.append(time.time() - t0)
matvec_s = float(np.median(_times))
Hu = H.dot(u)
herm_err = abs(float(u @ Hv) - float(Hu @ v)) / max(abs(float(u @ Hv)), 1.0)
log(f"stage=matvec matvec_s={matvec_s:.6g} matvec_min_s={min(_times):.6g} reps={REPS} "
    f"herm_err={herm_err:.6g}")
assert herm_err <= 1e-11, f"Hermiticity spot-check failed: {herm_err}"
del Hv, Hu, u, v

# --- ground-state Lanczos (stored CSR, fast OMP SpMV) ------------------------
e0 = float("nan"); e0_per_site = float("nan"); solve_s = 0.0; n_matvec = 0
szsz_r1 = float("nan")
if MODE == "solve":
    log(f"stage=lanczos_start tol={EIGSH_TOL} k=1 which=SA maxiter={EIGSH_MAXITER}")
    t0 = time.time()
    vals, vecs = H.eigsh(k=1, which="SA", tol=EIGSH_TOL, maxiter=EIGSH_MAXITER,
                         return_eigenvectors=True)
    solve_s = time.time() - t0
    e0 = float(vals[0]); e0_per_site = e0 / L
    log(f"stage=lanczos_done e0={e0:.17g} e0_per_site={e0_per_site:.17g} solve_s={solve_s:.6g}")

    # bonus: szsz_r1 = <S^z_i S^z_{i+1}> via the symmetric operator (1/L) sum_i Sz_i Sz_{i+1}
    psi = vecs[:, 0]
    zz_avg = [[1.0 / L, i, (i + 1) % L] for i in range(L)]
    Ozz = hamiltonian([["zz", zz_avg]], [], basis=basis, dtype=np.float64,
                      check_symm=False, check_herm=False, check_pcon=False)
    szsz_r1 = float(np.real(Ozz.expt_value(psi)))
    log(f"stage=observable szsz_r1={szsz_r1:.12g} oracle=-4/9={-4/9:.12g}")

# --- write observables TSV ---------------------------------------------------
oracle_e0ps = -2.0 / 3.0
rel_err = abs(e0_per_site - oracle_e0ps) / abs(oracle_e0ps) if MODE == "solve" else float("nan")
with open(OUTPUT, "w") as f:
    f.write("L\tmode\tsectors\tNs\tT_Sz0\tgroup_order\tnnz\tmatrix_gb\te0\te0_per_site\t"
            "oracle_e0ps\trel_err\tszsz_r1\tbasis_build_s\tmatrix_build_s\tmatvec_s\tsolve_s\t"
            "herm_err\tomp_threads\n")
    f.write(f"{L}\t{MODE}\t{SECTORS}\t{Ns}\t{T}\t{G}\t{nnz}\t{mat_gb:.4f}\t{e0:.17g}\t"
            f"{e0_per_site:.17g}\t{oracle_e0ps:.17g}\t{rel_err:.6g}\t{szsz_r1:.12g}\t"
            f"{basis_build_s:.6g}\t{matrix_build_s:.6g}\t{matvec_s:.6g}\t{solve_s:.6g}\t"
            f"{herm_err:.6g}\t{os.environ.get('OMP_NUM_THREADS', '?')}\n")
log(f"stage=complete output={OUTPUT} rel_err={rel_err:.6g}")
