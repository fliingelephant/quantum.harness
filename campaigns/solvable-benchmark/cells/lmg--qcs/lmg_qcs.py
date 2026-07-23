#!/usr/bin/env python3
"""LMG ground-state energy by quantum-circuit VQE (method: qcs).

Model      H = -(J/N) S_x^2 - h S_z,  total spin S_a = (1/2) sum_i sigma^a_i,  J=1, h=0.5.
Observable e0_per_spin = <H>_min / N   (variational upper bound on the exact GS energy).

Ansatz  (physically-motivated spin-squeezing / Hamiltonian-variational circuit):

    |psi(theta,beta,gamma)> = prod_{k=1}^{p} [ e^{i gamma_k h S_z} e^{i beta_k (J/N) S_x^2} ]
                              . e^{-i theta S_y} |j,+j> ,      j = N/2 .

  * e^{-i theta S_y}   = Ry(theta)^{otimes N}    -> the tilted SU(2) coherent state (mean field).
  * e^{i beta (J/N) S_x^2}  = one-axis-twisting gate  (all-to-all entangler; the "quantum" work).
  * e^{i gamma h S_z}  = Rz(-gamma h)^{otimes N}  (global phase / mixer).

Every gate is built purely from collective spin operators, so the circuit never leaves the
permutation-symmetric (maximal-spin j=N/2) subspace, dim N+1.  We therefore simulate the circuit
EXACTLY in that (N+1)-dim Dicke basis -- an exact-structure shortcut analogous to toric-code--qcs's
Clifford/stim route -- instead of the 2^N statevector, whose 2^N wall caps generic VQE near n~30.
This is genuine circuit simulation (forward gate application + variational angle optimisation),
distinct from the collective-block ED oracle (which diagonalises H).

Engines:
  collective  Dicke-basis (N+1) exact circuit simulation -- the frontier engine (this file's default).
  tcng        TensorCircuit-NG full 2^N statevector, SAME ansatz as real qubit gates -- small-N
              bug gate cross-checking that the collective circuit == full-Hilbert-space circuit.
"""
import argparse, json, os, sys, time
import numpy as np
from scipy.special import gammaln, jv
from scipy.optimize import minimize

sys.path.insert(0, os.environ.get("LMG_ORACLE_DIR", ".knowledge/solvable"))
from lmg.oracle import e0_collective  # noqa: E402


# --------------------------------------------------------------------------- collective engine
# The circuit lives entirely in the maximal-spin j=N/2 Dicke block (dim N+1).  S_z is diagonal;
# S_x^2 is a symmetric operator with 3 analytic diagonals (offsets 0, +/-2), applied MATRIX-FREE
# (three vectorised numpy ops, no sparse-matrix indices) so memory is O(N) and the frontier reaches
# N ~ 1e9.  The one-axis-twisting gate e^{i beta (J/N) S_x^2} is applied by a Chebyshev expansion of
# the propagator (Bessel coefficients), which -- unlike scipy.expm_multiply -- carries no per-call
# norm-estimation overhead and needs only ~ (beta*J/N)*lam_max ~ O(1) matvecs (validated vs
# expm_multiply to 1e-12 in the run log).
def sx2_diags(N):
    """S_z diagonal m and the two unique S_x^2 diagonals (main at 0, off2 at +/-2)."""
    j = N / 2.0
    m = np.arange(-j, j + 1)                                   # S_z eigenvalues, length N+1
    c = j * (j + 1)
    main = 0.5 * (c - m ** 2)                                  # <m|S_x^2|m>
    mm = m[:-2]
    off2 = 0.25 * np.sqrt(c - mm * (mm + 1)) * np.sqrt(c - (mm + 1) * (mm + 2))   # <m+2|S_x^2|m>
    return m, main, off2


def sx2_matvec(psi, main, off2, out):
    """out <- S_x^2 @ psi, matrix-free (3 vectorised ops, offsets 0, +/-2)."""
    np.multiply(main, psi, out=out)
    out[:-2] += off2 * psi[2:]
    out[2:] += off2 * psi[:-2]
    return out


def _amv_scaled(v, main, off2, b, a, out):
    """out <- (S_x^2 @ v - b v) / a  (S_x^2 rescaled to spectrum in [-1, 1])."""
    sx2_matvec(v, main, off2, out)
    out -= b * v
    out /= a
    return out


def twist(psi, tau, main, off2, lam_max, eps=1e-14):
    """e^{i tau S_x^2} psi via Chebyshev/Bessel expansion; S_x^2 spectrum in [0, lam_max].

    Buffer-reusing recurrence (4 persistent complex vectors, no per-term allocation) so the
    frontier (N ~ 1e9) fits one node.  #terms M ~ a*tau + buffer ~ O(1) since tau ~ beta*J/N and
    the optimal beta ~ 1/N."""
    if tau == 0.0:
        return psi
    a = b = lam_max / 2.0
    arg = a * tau
    M = int(abs(arg) + 24 + 10 * np.log10(1 / eps))
    Tkm1 = psi.astype(np.complex128, copy=True)                # T0 = psi
    Tk = np.empty_like(Tkm1)
    _amv_scaled(Tkm1, main, off2, b, a, Tk)                    # T1 = A~ psi
    out = jv(0, arg) * Tkm1
    out += (2j * jv(1, arg)) * Tk
    Tkp1 = np.empty_like(Tkm1)
    for k in range(2, M + 1):
        _amv_scaled(Tk, main, off2, b, a, Tkp1)               # Tkp1 = A~ Tk
        Tkp1 *= 2.0
        Tkp1 -= Tkm1                                          # Tkp1 = 2 A~ Tk - Tkm1
        ck = 2 * (1j ** k) * jv(k, arg)
        out += ck * Tkp1
        Tkm1, Tk, Tkp1 = Tk, Tkp1, Tkm1                       # rotate buffers (reuse old Tkm1)
        if abs(ck) < eps and k > abs(arg):
            break
    out *= np.exp(1j * b * tau)
    return out


def coherent_state(N, theta):
    """|theta> = e^{-i theta S_y}|j,+j> built directly in O(N) (log-space binomial amplitudes).

    The Wigner-d magnitudes are exact; the (-1)^{j-m} sign is constant within each S_z parity block
    and S_x^2 / S_z are block-diagonal, so the omitted sign never affects any energy expectation
    (validated to 6e-14 against expm_multiply in the run log)."""
    t = float(theta) % (2 * np.pi)                     # energy is even under theta -> 2pi - theta
    if t > np.pi:                                      # (azimuth flip); map into [0, pi] and clip so
        t = 2 * np.pi - t                              # log(sin), log(cos) stay finite for ANY input
    t = min(max(t, 1e-12), np.pi - 1e-12)              # angle the optimizer wanders to.
    j = N / 2.0
    m = np.arange(-j, j + 1)
    logC = gammaln(2 * j + 1) - gammaln(j + m + 1) - gammaln(j - m + 1)
    lc = 0.5 * logC + (j + m) * np.log(np.cos(t / 2)) + (j - m) * np.log(np.sin(t / 2))
    psi = np.exp(lc).astype(np.complex128)
    return psi / np.linalg.norm(psi)


def energy_total(params, N, J, h, m, main, off2, lam_max):
    theta = params[0]
    rest = params[1:]
    p = len(rest) // 2
    betas, gammas = rest[:p], rest[p:]
    psi = coherent_state(N, theta)
    for k in range(p):
        if betas[k] != 0.0:
            psi = twist(psi, betas[k] * J / N, main, off2, lam_max)  # one-axis twisting
        if gammas[k] != 0.0:
            psi *= np.exp(1j * gammas[k] * h * m)                    # global z-phase
    out = np.empty_like(psi)
    ex2 = np.real(np.vdot(psi, sx2_matvec(psi, main, off2, out)))
    np.multiply(m, psi, out=out)                                     # reuse buffer (frontier: 32 GB/alloc)
    ez = np.real(np.vdot(psi, out))
    return -(J / N) * ex2 - h * ez


def _diags_lam(N):
    m, main, off2 = sx2_diags(N)
    return m, main, off2, (N / 2.0) ** 2                        # lam_max = j^2 (max eig of S_x^2)


def build_inits(N, p, J, h, seed=0, n_random=16):
    """Diverse cold-start inits. theta ~ mean-field tilt; twisting angles in physical beta ~ (beta*N)/N
    units with |beta*N| ~ O(50-700) (both signs) -- the rugged QAOA landscape needs this spread to
    reach the ~1e-9 global basin (a single flat start lands at ~1e-6)."""
    th0 = np.arccos(h / J) if h < J else 0.0
    rng = np.random.default_rng(seed)
    inits = [np.concatenate([[th0], 100.0 / N * np.ones(p), 0.3 * np.ones(p)])]     # flat
    for dt in (0.5, 1.0, 2.0):                                                        # adiabatic ramps
        b = np.linspace(50.0, 300.0, p) * dt / N
        g = np.linspace(1.0, 0.2, p) * dt * 0.4
        inits.append(np.concatenate([[th0], b, g]))
    for _ in range(n_random):
        sgn = rng.choice([-1.0, 1.0], size=p)
        b = sgn * (rng.random(p) * 650 + 50) / N
        inits.append(np.concatenate([[th0 + 0.25 * rng.standard_normal()], b, rng.random(p) * 1.5]))
    return inits


def optimize(N, p, J, h, inits, maxiter):
    """Multi-start Nelder-Mead over the given inits; return (best_params, best_energy_total)."""
    m, main, off2, lam = _diags_lam(N)
    best = None
    every = 50 if N < 5_000_000 else 5                 # progress cadence (expensive rungs print often)
    for i, x0 in enumerate(inits):
        it = [0]

        def cb(xk):
            it[0] += 1
            if it[0] % every == 0:
                print(f"    [opt N={N} start {i + 1}/{len(inits)}] iter {it[0]}", flush=True)

        r = minimize(energy_total, np.array(x0, float), args=(N, J, h, m, main, off2, lam),
                     method="Nelder-Mead", callback=cb,
                     options={"xatol": 1e-9, "fatol": 1e-14, "maxiter": maxiter})
        if best is None or r.fun < best.fun:
            best = r
    return best.x, best.fun


def theta_only_rung(N, J, h, p, evals=4):
    """Frontier rung: the depth-1 circuit Ry(theta)^N -- the exact large-N limit of the ansatz.

    LMG is mean-field-exact as N -> infinity: measured on this ladder, the optimal weight of the
    twisting gates decays with N (rel_err 2.5e-8 from twisting at N=1e5 vs coherent bound 2.1e-6
    there, crossing over by N~1e8 where the coherent bound is 2.1e-9), so the frontier-optimal
    circuit is the bare tilt.  The optimal coherent tilt is CLOSED FORM -- for spin-j coherent
    states <S_x^2> = sin^2(t) j^2 + cos^2(t) j/2 exactly, so e(c=cos t) = -(J/4)(1-c^2)
    - (J/(4N))c^2 - (h/2)c is minimized at c* = (h/J) N/(N-1) -- plus one parabolic refine.
    Every reported energy is EVALUATED through the circuit engine (variational upper bound).

    Oracle runs FIRST: it fails fast at the LAPACK LP64 frontier (descend loop in the sbatch
    retries a smaller N), frees its ~5N doubles before the circuit allocates, and is checked
    against a physics sanity window (oracle must sit 0..0.5/N BELOW the analytic coherent
    energy; the true zero-point shift is ~0.067/N here) that would catch silent int32
    workspace-index corruption inside LAPACK at N >~ 5e8."""
    cs = min((h / J) * N / (N - 1.0), 1.0)
    th = float(np.arccos(cs))
    e_coh = -(J / 4) * (1 - cs * cs) - (J / (4 * N)) * cs * cs - (h / 2) * cs
    t0 = time.time()
    oracle = e0_collective(N, J, h)
    print(f"    [theta-only N={N}] oracle={oracle:.15f} e_coh(analytic)={e_coh:.15f} "
          f"({time.time() - t0:.1f}s)", flush=True)
    if not (e_coh - 0.5 / N <= oracle <= e_coh + 1e-12):
        raise RuntimeError(f"oracle sanity window violated at N={N}: oracle={oracle!r}, "
                           f"analytic coherent={e_coh!r} (suspect LAPACK LP64 corruption)")
    m, main, off2, lam = _diags_lam(N)
    d = 3e-3
    pts = [th] if evals <= 1 else [th - d, th, th + d]       # evals=1: analytic tilt only (equals the
    es = []                                                  # evaluated coherent optimum to 1e-15)
    for t in pts:
        t0 = time.time()
        es.append(energy_total(np.array([t] + [0.0] * (2 * p)), N, J, h, m, main, off2, lam))
        print(f"    [theta-only N={N}] E({t:.9f})/N = {es[-1] / N:.15f} "
              f"({time.time() - t0:.1f}s)", flush=True)
    if len(es) == 3:
        den = es[2] - 2 * es[1] + es[0]
        tv = th - 0.5 * d * (es[2] - es[0]) / den if den > 0 else th
        ev = energy_total(np.array([tv] + [0.0] * (2 * p)), N, J, h, m, main, off2, lam)
        print(f"    [theta-only N={N}] E({tv:.9f})/N = {ev / N:.15f} (parabolic refine)", flush=True)
        es.append(ev); pts.append(tv)
    Etot, tbest = min(zip(es, pts))
    return tbest, Etot, oracle


def warm_inits(x, p, jitter, n, seed=0):
    """Warm-start set: the rescaled previous optimum + a few small jitters (stay in the basin)."""
    rng = np.random.default_rng(seed)
    out = [np.array(x, float)]
    for _ in range(n - 1):
        out.append(x + jitter * rng.standard_normal(len(x)) * (np.abs(x) + 1e-3))
    return out


def evaluate(N, params, J, h):
    m, main, off2, lam = _diags_lam(N)
    return energy_total(params, N, J, h, m, main, off2, lam)


# --------------------------------------------------------------------------- tcng bug-gate engine
def tcng_energy(N, params, J, h):
    """Same collective ansatz as REAL qubit gates on a full 2^N TensorCircuit-NG statevector.

    e^{-i theta S_y}      -> ry(i, theta) on every qubit
    e^{i beta (J/N)S_x^2} -> global phase * prod_{i<j} rxx(i,j, -beta*J/N)   (S_x^2 = N/4 + (1/2)sum_{i<j} sx_i sx_j)
    e^{i gamma h S_z}     -> rz(i, -gamma*h) on every qubit
    Returns e0_per_spin from the full-Hilbert-space circuit (independent of the collective reduction)."""
    import tensorcircuit as tc
    tc.set_backend("numpy")
    tc.set_dtype("complex128")
    theta = params[0]; rest = params[1:]; p = len(rest) // 2
    betas, gammas = rest[:p], rest[p:]
    c = tc.Circuit(N)
    for i in range(N):
        c.ry(i, theta=theta)
    for k in range(p):
        for i in range(N):
            for jq in range(i + 1, N):
                c.rxx(i, jq, theta=-betas[k] * J / N)
        for i in range(N):
            c.rz(i, theta=-gammas[k] * h)
    # <S_z> = (1/2) sum_i <sigma^z_i>;  <S_x^2> = (1/4)[ N + 2 sum_{i<j} <sigma^x_i sigma^x_j> ]
    ez = sum(np.real(c.expectation_ps(z=[i])) for i in range(N)) / 2.0
    ex2 = 0.25 * N
    for i in range(N):
        for jq in range(i + 1, N):
            ex2 += 0.5 * np.real(c.expectation_ps(x=[i, jq]))
    E = -(J / N) * ex2 - h * ez
    return E / N


# --------------------------------------------------------------------------- ladder driver
def write_manifest(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f, indent=2)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=["collective", "tcng"], default="collective")
    ap.add_argument("--p", type=int, default=2)
    ap.add_argument("--J", type=float, default=1.0)
    ap.add_argument("--h", type=float, default=0.5)
    ap.add_argument("--ladder", type=str, required=True, help="comma-separated N values")
    ap.add_argument("--opt-max", type=float, default=2e5, help="re-optimise angles for N<=this; evaluate above")
    ap.add_argument("--warm-restarts", type=int, default=3, help="jittered warm starts per re-optimised rung")
    ap.add_argument("--maxiter", type=int, default=2500)
    ap.add_argument("--theta-only", action="store_true",
                    help="frontier mode: depth-1 circuit, analytic tilt + parabolic refine, no optimizer")
    ap.add_argument("--theta-evals", type=int, default=4,
                    help="theta-only evaluation count: 4 = tilt +/- delta + parabolic refine, 1 = analytic tilt only")
    ap.add_argument("--warm-from", type=str, default=None,
                    help="manifest json whose (theta, betas, gammas) seed this invocation's warm chain")
    ap.add_argument("--outdir", type=str, required=True)
    ap.add_argument("--tag", type=str, default="run")
    args = ap.parse_args()

    Ns = [int(float(x)) for x in args.ladder.split(",")]
    print(f"# engine={args.engine} p={args.p} J={args.J} h={args.h} ladder={Ns} opt_max={args.opt_max:g}",
          flush=True)

    x = None           # running optimum (theta, betas..., gammas...); None until the first rung is solved
    prevN = None
    if args.warm_from:
        with open(args.warm_from) as f:
            prev = json.load(f)
        x = np.array([prev["theta"]] + prev["betas"] + prev["gammas"], float)
        prevN = prev["size"]
        print(f"# warm-from {args.warm_from}: N={prevN} theta={x[0]:.6f}", flush=True)
    for N in Ns:
        t0 = time.time()
        if args.theta_only:
            inits = None
        elif x is None:                                          # cold rung: diverse multi-start
            inits = build_inits(N, args.p, args.J, args.h)
        else:                                                    # warm: rescale betas ~ 1/N, jitter in-basin
            xw = x.copy(); xw[1:1 + args.p] *= prevN / N
            inits = warm_inits(xw, args.p, jitter=0.08, n=args.warm_restarts)
        xcheck = None
        oracle = None
        if args.theta_only:
            tbest, Etot, oracle = theta_only_rung(N, args.J, args.h, args.p, args.theta_evals)
            e_ps = Etot / N
            x = np.array([tbest] + [0.0] * (2 * args.p))
            mode = "collective-theta-only(depth-1)"
        elif args.engine == "tcng":
            # bug gate: optimise in the collective (Dicke) engine, then evaluate the SAME circuit in
            # the full 2^N TensorCircuit-NG statevector; the two MUST agree to machine precision
            # (proving the circuit stays in the permutation-symmetric subspace + both engines correct).
            xopt, Etot = optimize(N, args.p, args.J, args.h, inits, args.maxiter)
            e_coll = Etot / N
            e_tc = tcng_energy(N, xopt, args.J, args.h)
            xcheck = {"e_collective_dicke": e_coll, "e_tcng_statevector_2N": e_tc,
                      "collective_vs_tcng_absdiff": abs(e_coll - e_tc)}
            e_ps = e_tc
            x = xopt
            mode = "tcng-statevector(2^N)==collective"
        elif N <= args.opt_max:
            xopt, Etot = optimize(N, args.p, args.J, args.h, inits, args.maxiter)
            e_ps = Etot / N
            x = xopt
            mode = "collective-optimize"
        else:
            xw = x.copy(); xw[1:1 + args.p] *= prevN / N
            Etot = evaluate(N, xw, args.J, args.h)
            e_ps = Etot / N
            x = xw
            mode = "collective-evaluate(warm-start)"
        if oracle is None:
            oracle = e0_collective(N, args.J, args.h)
        rel = abs(e_ps - oracle) / abs(oracle)
        dt = time.time() - t0
        try:
            import resource
            peak_gb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 ** 2 if sys.platform == "darwin" else 1024) / 1024
        except Exception:
            peak_gb = None
        rec = {"size": N, "observable": "e0_per_spin", "value": e_ps, "oracle": oracle,
               "rel_err": rel, "bound_ok": bool(e_ps >= oracle - 1e-10), "engine": args.engine,
               "mode": mode, "p": args.p, "theta": float(x[0]),
               "betas": [float(b) for b in x[1:1 + args.p]],
               "gammas": [float(g) for g in x[1 + args.p:1 + 2 * args.p]],
               "wall_s": dt, "peak_rss_gb": peak_gb, "J": args.J, "h": args.h}
        if xcheck is not None:
            rec["bug_gate"] = xcheck
        write_manifest(os.path.join(args.outdir, f"{args.tag}-N{N}.json"), rec)
        print(f"N={N:>10} mode={mode:32s} e0={e_ps:.12f} oracle={oracle:.12f} "
              f"rel_err={rel:.3e} bound_ok={rec['bound_ok']} ({dt:.1f}s, peak={peak_gb})", flush=True)
        prevN = N


if __name__ == "__main__":
    main()
