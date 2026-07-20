#!/usr/bin/env python3
"""TFIM chain ED via QuSpin — full symmetry inventory (translation k=0,
reflection parity +1, global spin-flip Z2 +1).

    H = -J sum_i sigma^z_i sigma^z_{i+1} - h sum_i sigma^x_i,  PBC, PAULI operators.

Observable: e0_per_site = E_ground / L, compared against the free-fermion oracle
(.knowledge/solvable/tfim-chain/oracle.py).

Why QuSpin here: the ground-state sector needs all three symmetries.  XDiag.jl
resolves translation x reflection only (no internal spin-flip constructor); the
spin-flip Z2 halves the block dimension D, which is the lever that brings L=36
under the per-run caps.  QuSpin's spin_basis_1d has zblock (spin inversion)
natively and defaults to Pauli operators (pauli=True) matching the oracle.

Route: matrix-free Lanczos.  quantum_LinearOperator recomputes the matvec on the
fly (memory = basis arrays + O(ncv) Lanczos vectors), avoiding a ~D*L-nonzero
sparse matrix that would be hundreds of GB at L=36.

Usage: tfim_ed_quspin.py L OUTPUT [MODE=solve|probe]
"""
import os
import sys
import time

import numpy as np

L = int(sys.argv[1])
OUTPUT = sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else "solve"
J = 1.0
h = 1.0
EIGSH_TOL = 1.0e-12          # ARPACK relative tol; matches XDiag's 1e-12 target
EIGSH_MAXITER = 5000
K_EIG = 1

assert L >= 4 and L % 2 == 0, "L must be even and >= 4"
assert MODE in ("solve", "probe")


def log(msg):
    print(f"PROGRESS t={time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}", flush=True)


log(f"stage=setup L={L} J={J} h={h} boundary=PBC sector=k0_reflection+1_spinflip+1 mode={MODE} "
    f"omp={os.environ.get('OMP_NUM_THREADS', '?')}")

from quspin.basis import spin_basis_1d              # noqa: E402
from quspin.operators import quantum_LinearOperator  # noqa: E402

# --- basis: full symmetry inventory ------------------------------------------
t0 = time.time()
basis = spin_basis_1d(L, kblock=0, pblock=1, zblock=1, pauli=True)
basis_build_s = time.time() - t0
Ns = basis.Ns
# rough expected D ~ 2^L / (4 L) (dihedral order 2L times spin-flip Z2)
approx_dim = 2.0 ** L / (4 * L)
log(f"stage=dimension Ns={Ns} approx_2L_over_4L={approx_dim:.6g} ratio={Ns/approx_dim:.4f} "
    f"basis_build_s={basis_build_s:.6g}")

# --- operators (Pauli convention) --------------------------------------------
zz = [[-J, i, (i + 1) % L] for i in range(L)]
xf = [[-h, i] for i in range(L)]
static = [["zz", zz], ["x", xf]]
# full construction-time checks only while cheap; explicit spot-check always on
do_checks = L <= 24
H = quantum_LinearOperator(static, basis=basis, dtype=np.float64,
                           check_symm=do_checks, check_herm=do_checks, check_pcon=False)
log(f"stage=operator term_count={2 * L} dtype=float64 representation=quantum_LinearOperator "
    f"construction_checks={do_checks}")

# --- matvec rate + Hermiticity spot-check ------------------------------------
rng = np.random.default_rng(11)
v = rng.standard_normal(Ns); v /= np.linalg.norm(v)
u = rng.standard_normal(Ns); u /= np.linalg.norm(u)
_ = H.dot(v)                                   # warm-up (first-touch / any JIT)
reps = int(sys.argv[4]) if len(sys.argv) > 4 else 3
_times = []
for _ in range(reps):
    t0 = time.time(); Hv = H.dot(v); _times.append(time.time() - t0)
matvec_s = float(np.median(_times))
Hu = H.dot(u)
herm_err = abs(float(u @ Hv) - float(Hu @ v)) / max(abs(float(u @ Hv)), 1.0)
log(f"stage=matvec matvec_s={matvec_s:.6g} matvec_min_s={min(_times):.6g} reps={reps} herm_err={herm_err:.6g}")
assert herm_err <= 1e-11, f"Hermiticity spot-check failed: {herm_err}"
del Hv, Hu, u, v

# --- ground-state Lanczos (matrix-free, matvec-counted) ----------------------
e0 = float("nan"); e0_per_site = float("nan"); solve_s = 0.0; n_matvec = 0
if MODE == "solve":
    from scipy.sparse.linalg import LinearOperator, eigsh

    class _C:
        n = 0

    def _mv(x):
        _C.n += 1
        return H.dot(x)

    A = LinearOperator((Ns, Ns), matvec=_mv, dtype=np.float64)
    log(f"stage=lanczos_start tol={EIGSH_TOL} k={K_EIG} which=SA maxiter={EIGSH_MAXITER}")
    t0 = time.time()
    vals = eigsh(A, k=K_EIG, which="SA", tol=EIGSH_TOL, maxiter=EIGSH_MAXITER,
                 return_eigenvectors=False)
    solve_s = time.time() - t0
    e0 = float(np.min(vals))
    e0_per_site = e0 / L
    n_matvec = _C.n
    log(f"stage=lanczos_done e0={e0:.17g} e0_per_site={e0_per_site:.17g} "
        f"solve_s={solve_s:.6g} n_matvec={n_matvec}")

# --- write observables TSV ---------------------------------------------------
with open(OUTPUT, "w") as f:
    f.write("L\tmode\tNs\te0\te0_per_site\tbasis_build_s\tmatvec_s\tsolve_s\t"
            "n_matvec\therm_err\tomp_threads\n")
    f.write(f"{L}\t{MODE}\t{Ns}\t{e0:.17g}\t{e0_per_site:.17g}\t{basis_build_s:.6g}\t"
            f"{matvec_s:.6g}\t{solve_s:.6g}\t{n_matvec}\t{herm_err:.6g}\t"
            f"{os.environ.get('OMP_NUM_THREADS', '?')}\n")
log(f"stage=complete output={OUTPUT}")
