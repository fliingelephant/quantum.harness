#!/usr/bin/env python3
"""TensorCircuit-NG / JAX VQE for the 1D Hubbard chain (Lieb-Wu), half filling.

Method (qcs): number-conserving Hamiltonian-Variational Ansatz over a
dimer-product reference (exact 2-site Hubbard ground state on each even bond),
exact full-statevector forward simulation, reverse-mode AD, L-BFGS-B.

Encoding: 2L qubits, blocked Jordan-Wigner ordering (up site i -> qubit i,
down site i -> qubit L+i), matching the oracle's ED exactly (verified |diff|=0
at L<=8 locally). The energy is <psi|H|psi>/L with H the exact PBC Hubbard
Pauli sum (JW wrap strings included), so the measured energy is exact
regardless of the ansatz. All ansatz gates conserve (N_up, N_dn); within the
fixed-number sector the JW wrap string reduces to a parity sign, implemented
as wrap_sign = +1 if (L/2) odd else -1 on the wrap-bond hop angle.

Scaling engine: the depth-D layer stack runs under jax.lax.scan with nested
jax.checkpoint (rematerialization), and the energy is a custom-VJP quadratic
form (backward = one extra H|psi> application), so peak memory stays at a few
dozen statevectors instead of #gates statevectors. TensorCircuit-NG builds the
reference/cross-check circuit (validated against the scan engine in-job); the
scan path follows the tc skill's guidance to express deep repeated layers with
JAX control flow.

Reads QCS_RUN_SPEC (json). Emits PROGRESS lines, writes manifest.json
incrementally after every (L, depth) block.
"""
import json
import os
import pathlib
import platform
import time

import numpy as np
from scipy import optimize

os.environ.setdefault("JAX_ENABLE_X64", "true")
os.environ.setdefault("JAX_PLATFORM_NAME", "cpu")

import jax
import jax.numpy as jnp
import tensorcircuit as tc


def emit(msg):
    print(msg, flush=True)


class _TimeUp(Exception):
    """Raised inside the objective when the per-optimization wall budget is hit."""


# --------------------------------------------------------------------------- #
# Hamiltonian: 1D Hubbard, PBC, half filling, blocked Jordan-Wigner Pauli sum. #
# Verified against the oracle ED to machine precision at L=2,4,6,8 (local).   #
# --------------------------------------------------------------------------- #
def hubbard_pauli_sum(L, t=1.0, U=4.0, bonds_filter=None):
    n = 2 * L
    structures, weights = [], []

    def add(paulis, w):
        s = [0] * n
        for q, p in paulis.items():
            s[q] = p
        structures.append(s)
        weights.append(float(w))

    for sig in (0, 1):
        off = 0 if sig == 0 else L
        for i in range(L):
            j = (i + 1) % L
            if bonds_filter is not None and (i, j) not in bonds_filter:
                continue
            if j == 0:  # PBC wrap bond: JW string over the interior qubits
                lo, hi = off + 0, off + (L - 1)
                xx = {lo: 1, hi: 1}
                yy = {lo: 2, hi: 2}
                for q in range(off + 1, off + (L - 1)):
                    xx[q] = 3
                    yy[q] = 3
                add(xx, -t / 2.0)
                add(yy, -t / 2.0)
            else:
                a, b = off + i, off + j
                add({a: 1, b: 1}, -t / 2.0)
                add({a: 2, b: 2}, -t / 2.0)

    add({}, U * L / 4.0)
    for i in range(L):
        add({i: 3}, -U / 4.0)
        add({L + i: 3}, -U / 4.0)
        add({i: 3, L + i: 3}, U / 4.0)
    return structures, weights


_Xm = np.array([[0, 1], [1, 0]], dtype=np.complex128)
_Ym = np.array([[0, -1j], [1j, 0]], dtype=np.complex128)
_Zm = np.array([[1, 0], [0, -1]], dtype=np.complex128)
_Pm = {1: _Xm, 2: _Ym, 3: _Zm}


def bonds(L):
    even = [(i, (i + 1) % L) for i in range(0, L, 2)]
    odd = [(i, (i + 1) % L) for i in range(1, L, 2)]
    return even, odd


# ---------------- dimer reference (numpy; fixed gates) ----------------------
def dimer_gate(U):
    """16x16 unitary: |0000> on (up_i, up_{i+1}, dn_i, dn_{i+1}) -> exact 2-site
    OBC Hubbard ground state in the (1,1) sector."""
    s, w = hubbard_pauli_sum(2, 1.0, U, bonds_filter={(0, 1)})
    H = np.zeros((16, 16), dtype=np.complex128)
    for codes, wt in zip(s, w):
        m = np.array([[1.0 + 0j]])
        for c in codes:
            m = np.kron(m, np.eye(2) if c == 0 else _Pm[c])
        H += wt * m
    sector = [b for b in range(16)
              if ((b >> 3) & 1) + ((b >> 2) & 1) == 1 and ((b >> 1) & 1) + (b & 1) == 1]
    sub = H[np.ix_(sector, sector)]
    ev, vec = np.linalg.eigh(sub)
    gs = np.zeros(16, dtype=np.complex128)
    gs[sector] = vec[:, 0]
    M = np.eye(16, dtype=np.complex128)
    M[:, 0] = gs
    Q, R = np.linalg.qr(M)
    Q = Q * (R[0, 0] / abs(R[0, 0])).conjugate()
    assert np.allclose(Q[:, 0], gs, atol=1e-12)
    return Q, float(ev[0])


# ---------------- jnp statevector engine ------------------------------------
def apply_gate(psi, U, qubits, n):
    k = len(qubits)
    U = U.reshape((2,) * (2 * k))
    psi = jnp.tensordot(U, psi, axes=(list(range(k, 2 * k)), list(qubits)))
    rest = [q for q in range(n) if q not in qubits]
    perm = [0] * n
    for pos, q in enumerate(qubits):
        perm[q] = pos
    for pos, q in enumerate(rest):
        perm[q] = k + pos
    return jnp.transpose(psi, axes=perm)


_HOP_ID = np.diag([1.0, 0.0, 0.0, 1.0]).astype(np.complex128)
_HOP_C = np.diag([0.0, 1.0, 1.0, 0.0]).astype(np.complex128)
_HOP_S = np.zeros((4, 4), dtype=np.complex128)
_HOP_S[1, 2] = _HOP_S[2, 1] = 1.0
_NN_ID = np.diag([1.0, 1.0, 1.0, 0.0]).astype(np.complex128)
_NN_PH = np.diag([0.0, 0.0, 0.0, 1.0]).astype(np.complex128)


def hop_gate(theta):
    """exp(-i theta (XX+YY)/2) on 2 qubits: identity on |00>,|11>; cos/-i sin mix."""
    return (jnp.asarray(_HOP_ID) + jnp.cos(theta) * jnp.asarray(_HOP_C)
            - 1j * jnp.sin(theta) * jnp.asarray(_HOP_S))


def nn_gate(theta):
    """exp(-i theta n(x)n): phase on |11>."""
    return jnp.asarray(_NN_ID) + jnp.exp(-1j * theta) * jnp.asarray(_NN_PH)


def pauli_apply(psi, codes, n):
    for q, c in enumerate(codes):
        if c:
            psi = apply_gate(psi, jnp.asarray(_Pm[c]), (q,), n)
    return psi


def make_engine(L, U, t=1.0):
    n = 2 * L
    even, odd = bonds(L)
    wrap_sign = 1.0 if (L // 2) % 2 == 1 else -1.0
    structures, weights = hubbard_pauli_sum(L, t, U)

    def hpsi(psi):
        acc = jnp.zeros_like(psi)
        for codes, w in zip(structures, weights):
            acc = acc + w * pauli_apply(psi, codes, n)
        return acc

    @jax.custom_vjp
    def energy_quad(psi):
        return jnp.real(jnp.vdot(psi, hpsi(psi)))

    def energy_fwd(psi):
        h = hpsi(psi)
        return jnp.real(jnp.vdot(psi, h)), h

    def energy_bwd(h, g):
        # E = <psi|H|psi> with H Hermitian: JAX cotangent for psi is 2 g conj(H psi)
        return (2.0 * g * jnp.conj(h),)

    energy_quad.defvjp(energy_fwd, energy_bwd)

    def apply_layer(psi, p):
        g = hop_gate(p[0])
        for (i, j) in even:
            psi = apply_gate(psi, g, (i, j), n)
            psi = apply_gate(psi, g, (L + i, L + j), n)
        go = hop_gate(p[1])
        gw = hop_gate(p[1] * wrap_sign)
        for (i, j) in odd:
            gg = gw if j == 0 else go
            psi = apply_gate(psi, gg, (i, j), n)
            psi = apply_gate(psi, gg, (L + i, L + j), n)
        gu = nn_gate(p[2])
        for i in range(L):
            psi = apply_gate(psi, gu, (i, L + i), n)
        return psi

    layer_ck = jax.checkpoint(apply_layer)

    def full_state(params, psi0):
        psi, _ = jax.lax.scan(lambda ps, p: (layer_ck(ps, p), None), psi0, params)
        return psi

    def energy_per_site(params, psi0):
        return energy_quad(full_state(params, psi0)) / L

    def reference_state():
        G, e_dimer = dimer_gate(U)
        psi = np.zeros((2,) * n, dtype=np.complex128)
        psi[tuple([0] * n)] = 1.0
        psi = jnp.asarray(psi)
        Gj = jnp.asarray(G)
        for k in range(0, L, 2):
            psi = apply_gate(psi, Gj, (k, k + 1, L + k, L + k + 1), n)
        return psi, e_dimer

    def particle_numbers(psi):
        nup, ndn = L / 2.0, L / 2.0
        for q in range(L):
            zc_up = [3 if x == q else 0 for x in range(n)]
            zc_dn = [3 if x == L + q else 0 for x in range(n)]
            nup -= 0.5 * float(jnp.real(jnp.vdot(psi, pauli_apply(psi, zc_up, n))))
            ndn -= 0.5 * float(jnp.real(jnp.vdot(psi, pauli_apply(psi, zc_dn, n))))
        return nup, ndn

    return {"energy_per_site": energy_per_site, "full_state": full_state,
            "reference_state": reference_state, "particle_numbers": particle_numbers,
            "wrap_sign": wrap_sign, "n_pauli_terms": len(weights),
            "structures": structures, "weights": weights}


# ---------------- tc cross-check (small L only) -----------------------------
def tc_crosscheck(L, U, params, engine, psi0):
    """Build the same reference + HVA via tc.Circuit + PauliStringSum2MVP and
    compare against the jnp scan engine energy at identical angles."""
    n = 2 * L
    G, _ = dimer_gate(U)
    c = tc.Circuit(n)
    for k in range(0, L, 2):
        c.any(k, k + 1, L + k, L + k + 1, unitary=G)
    even, odd = bonds(L)
    ws = engine["wrap_sign"]
    for layer_p in np.asarray(params):
        he, ho, uu = [float(x) for x in layer_p]
        gh = np.asarray(hop_gate(he))
        for (i, j) in even:
            c.any(i, j, unitary=gh)
            c.any(L + i, L + j, unitary=gh)
        for (i, j) in odd:
            gg = np.asarray(hop_gate(ho * (ws if j == 0 else 1.0)))
            c.any(i, j, unitary=gg)
            c.any(L + i, L + j, unitary=gg)
        gu = np.asarray(nn_gate(uu))
        for i in range(L):
            c.any(i, L + i, unitary=gu)
    psi = c.state()
    mvp = tc.quantum.PauliStringSum2MVP(engine["structures"], engine["weights"])
    e_tc = float(jnp.real(jnp.vdot(psi, mvp(psi)))) / L
    e_jnp = float(engine["energy_per_site"](jnp.asarray(params), psi0))
    return {"e_tc_circuit_mvp": e_tc, "e_jnp_scan": e_jnp,
            "abs_diff": abs(e_tc - e_jnp)}


# --------------------------------------------------------------------------- #
def run_one_L(L, cfg, warm, on_update):
    t = float(cfg.get("t", 1.0))
    U = float(cfg.get("U", 4.0))
    depths = [int(x) for x in ((cfg.get("depths_by_L") or {}).get(str(L)) or cfg["depths"])]
    seeds = [int(x) for x in cfg.get("seeds", [11])]
    maxiter = int((cfg.get("maxiter_by_L") or {}).get(str(L), cfg.get("maxiter", 300)))
    opt_budget_s = float((cfg.get("opt_budget_s_by_L") or {}).get(str(L), 1e9))
    eval_only = bool(cfg.get("eval_only", False))
    progress_every = int(cfg.get("progress_every", 10))
    do_tc_check = L <= int(cfg.get("tc_check_max_L", 6))
    anchors = (cfg.get("anchor_angles") or {}).get(str(L), [])
    e0_thermo = float(cfg.get("e0_thermo", -0.5737293678984545))
    e0_finite = (cfg.get("e0_finite") or {}).get(str(L))

    engine = make_engine(L, U, t)
    psi0, e_dimer = engine["reference_state"]()
    vg = jax.jit(jax.value_and_grad(engine["energy_per_site"]))
    energy_jit = jax.jit(engine["energy_per_site"])

    emit("PROGRESS setup " + json.dumps({
        "L": L, "qubits": 2 * L, "t": t, "U": U, "boundary": "PBC",
        "reference": "dimer-product", "e_dimer_per_site": e_dimer / 2.0,
        "wrap_sign": engine["wrap_sign"], "n_pauli_terms": engine["n_pauli_terms"],
        "wrap_string_weight": L, "depths": depths, "seeds": seeds,
        "maxiter": maxiter, "e0_thermo": e0_thermo, "e0_finite": e0_finite,
        "cores": len(os.sched_getaffinity(0)),
    }, sort_keys=True))

    started = time.perf_counter()
    result = {
        "L": L, "qubits": 2 * L, "t": t, "U": U, "boundary": "PBC",
        "reference": "dimer-product", "e_dimer_per_site": e_dimer / 2.0,
        "observable": "ground-state energy per site e0 = <H>/L (half filling)",
        "n_pauli_terms": engine["n_pauli_terms"], "wrap_string_weight": L,
        "e0_thermo": e0_thermo, "e0_finite": e0_finite,
        "gradient_check": None, "number_check": None, "tc_crosscheck": None,
        "anchor_evals": [], "records": [], "best": None, "wall_s": 0.0,
    }

    for a in anchors:
        ang = np.asarray(a["angles"], dtype=np.float64)
        val = float(energy_jit(jnp.asarray(ang), psi0))
        rec = {"depth": int(ang.shape[0]), "e_local_numpy": a["e"],
               "e_cluster_jax": val, "abs_diff": abs(val - a["e"])}
        result["anchor_evals"].append(rec)
        emit("PROGRESS anchor-eval " + json.dumps(rec, sort_keys=True))
        assert rec["abs_diff"] < 1e-8, f"anchor mismatch vs local numpy: {rec}"

    continuation = None
    for depth in depths:
        emit(f"PROGRESS depth-start L={L} depth={depth}")
        run_seeds = seeds if depth == depths[-1] else [seeds[0]]
        base = warm.get(depth, continuation)
        depth_runs = []
        for si, seed in enumerate(run_seeds):
            rng = np.random.default_rng(seed)
            x0 = rng.uniform(-0.05, 0.05, size=(depth, 3))
            if base is not None and np.shape(base) == x0.shape:
                x0 = np.asarray(base) + (0.0 if si == 0
                                         else rng.uniform(-0.03, 0.03, x0.shape))
            elif base is not None:
                m = min(depth, np.shape(base)[0])
                x0[:m] = np.asarray(base)[:m]
                x0[m:] *= 0.2

            if eval_only:
                t0 = time.perf_counter()
                fval = float(energy_jit(jnp.asarray(x0), psi0))
                eval_s = time.perf_counter() - t0
                rec = {
                    "depth": depth, "seed": seed, "energy_per_site": fval,
                    "rel_err_thermo": abs(fval - e0_thermo) / abs(e0_thermo),
                    "rel_err_finite": (abs(fval - e0_finite) / abs(e0_finite)
                                       if e0_finite is not None else None),
                    "zero_shot_transfer": True, "optimizer_success": True,
                    "iterations": 0, "function_evals": 1,
                    "compile_s": None, "warm_value_grad_s": None,
                    "optimizer_loop_s": eval_s, "angles": x0.tolist(),
                }
                depth_runs.append(rec)
                result["records"].append(rec)
                emit(f"PROGRESS seed-done L={L} depth={depth} seed={seed} "
                     f"e_per_site={fval:.12g} rel_err_thermo={rec['rel_err_thermo']:.4e} "
                     f"rel_err_finite={rec['rel_err_finite'] if rec['rel_err_finite'] is not None else 'n/a'} "
                     f"nit=0 zero_shot=True eval_s={eval_s:.1f}")
                continue

            t0 = time.perf_counter()
            cval, cgrad = vg(jnp.asarray(x0), psi0)
            jax.block_until_ready(cgrad)
            compile_s = time.perf_counter() - t0
            warm_times = []
            for _ in range(2):
                t0 = time.perf_counter()
                v, g = vg(jnp.asarray(x0), psi0)
                jax.block_until_ready(g)
                warm_times.append(time.perf_counter() - t0)
            emit(f"PROGRESS timing L={L} depth={depth} compile_s={compile_s:.1f} "
                 f"warm_value_grad_s={float(np.median(warm_times)):.3f}")

            if result["gradient_check"] is None and L <= int(cfg.get("grad_check_max_L", 12)):
                eps = 1e-6
                flat = x0.ravel().copy()
                fp, fm = flat.copy(), flat.copy()
                fp[0] += eps
                fm[0] -= eps
                fd = float((energy_jit(jnp.asarray(fp.reshape(x0.shape)), psi0)
                            - energy_jit(jnp.asarray(fm.reshape(x0.shape)), psi0))
                           / (2 * eps))
                ad = float(np.asarray(cgrad).ravel()[0])
                gc = {"ad": ad, "fd": fd, "abs_diff": abs(ad - fd)}
                result["gradient_check"] = gc
                emit("PROGRESS gradient-check " + json.dumps(gc, sort_keys=True))
                assert gc["abs_diff"] < 1e-6, \
                    f"AD/FD gradient mismatch (custom VJP convention?): {gc}"

            if do_tc_check and result["tc_crosscheck"] is None:
                tcx = tc_crosscheck(L, U, x0, engine, psi0)
                result["tc_crosscheck"] = tcx
                emit("PROGRESS tc-crosscheck " + json.dumps(tcx, sort_keys=True))
                assert tcx["abs_diff"] < 1e-9, f"tc vs jnp scan mismatch: {tcx}"

            it = [0]

            def cb(flat):
                it[0] += 1
                if it[0] == 1 or it[0] % progress_every == 0:
                    val = float(energy_jit(jnp.asarray(flat.reshape(depth, 3)), psi0))
                    rel = abs(val - e0_thermo) / abs(e0_thermo)
                    emit(f"PROGRESS optimize L={L} depth={depth} seed={seed} "
                         f"iter={it[0]} e_per_site={val:.12g} rel_err_thermo={rel:.4e}")

            t0 = time.perf_counter()
            best_seen = {"f": np.inf, "x": x0.ravel().astype(np.float64).copy(),
                         "n": 0}

            def val_grad(flat):
                v, g = vg(jnp.asarray(flat.reshape(depth, 3)), psi0)
                jax.block_until_ready(g)
                fv = float(v)
                best_seen["n"] += 1
                if fv < best_seen["f"]:
                    best_seen["f"] = fv
                    best_seen["x"] = np.array(flat, dtype=np.float64)
                if time.perf_counter() - t0 > opt_budget_s:
                    raise _TimeUp
                return fv, np.asarray(g, dtype=np.float64).ravel()

            time_up = False
            try:
                res = optimize.minimize(val_grad, x0.ravel(), method="L-BFGS-B",
                                        jac=True, callback=cb,
                                        options={"maxiter": maxiter,
                                                 "ftol": float(cfg.get("ftol", 1e-10)),
                                                 "gtol": float(cfg.get("gtol", 1e-7)),
                                                 "maxls": 8})
                nit, nfev, opt_ok = int(res.nit), int(res.nfev), bool(res.success)
                final = res.x.reshape(depth, 3)
                fval = float(energy_jit(jnp.asarray(final), psi0))
            except _TimeUp:
                time_up = True
                nit, nfev, opt_ok = it[0], best_seen["n"], False
                final = best_seen["x"].reshape(depth, 3)
                fval = best_seen["f"]
                emit(f"PROGRESS opt-budget-reached L={L} depth={depth} "
                     f"evals={nfev} best_e={fval:.12g}")
            if best_seen["f"] < fval:  # never report worse than the best seen
                final = best_seen["x"].reshape(depth, 3)
                fval = best_seen["f"]
            opt_s = time.perf_counter() - t0

            rec = {
                "depth": depth, "seed": seed, "energy_per_site": fval,
                "rel_err_thermo": abs(fval - e0_thermo) / abs(e0_thermo),
                "rel_err_finite": (abs(fval - e0_finite) / abs(e0_finite)
                                   if e0_finite is not None else None),
                "optimizer_success": opt_ok, "iterations": nit,
                "function_evals": nfev, "opt_budget_reached": time_up,
                "compile_s": compile_s,
                "warm_value_grad_s": float(np.median(warm_times)),
                "optimizer_loop_s": opt_s, "angles": final.tolist(),
            }
            depth_runs.append(rec)
            result["records"].append(rec)
            emit(f"PROGRESS seed-done L={L} depth={depth} seed={seed} "
                 f"e_per_site={fval:.12g} rel_err_thermo={rec['rel_err_thermo']:.4e} "
                 f"rel_err_finite={rec['rel_err_finite'] if rec['rel_err_finite'] is not None else 'n/a'} "
                 f"nit={rec['iterations']}")
        best_d = min(depth_runs, key=lambda r: r["energy_per_site"])
        continuation = np.asarray(best_d["angles"])
        warm[depth] = continuation
        result["best"] = min(result["records"], key=lambda r: r["energy_per_site"])
        result["wall_s"] = time.perf_counter() - started
        on_update(result)

    # particle-number conservation at the best angles (plain forward pass)
    best = result["best"]
    psi_best = engine["full_state"](jnp.asarray(best["angles"]), psi0)
    nup, ndn = engine["particle_numbers"](psi_best)
    result["number_check"] = {"N_up": nup, "N_dn": ndn, "target": L / 2.0,
                              "abs_dev": max(abs(nup - L / 2.0), abs(ndn - L / 2.0))}
    emit("PROGRESS number-check " + json.dumps(result["number_check"], sort_keys=True))
    result["wall_s"] = time.perf_counter() - started
    on_update(result)
    return result


def main():
    spec = json.loads(pathlib.Path(os.environ["QCS_RUN_SPEC"]).read_text())
    cfg = spec["cells"][0]["params"]
    run_dir = pathlib.Path(spec["run_dir"])
    run_dir.mkdir(parents=True, exist_ok=True)

    Ls = [int(x) for x in cfg.get("Ls", [cfg.get("L", 6)])]
    tc.set_backend("jax")
    tc.set_dtype("complex128")
    tc.set_contractor("greedy")

    emit(f"PROGRESS stack-smoke {jax.devices()} tc={getattr(tc, '__version__', '?')} "
         f"Ls={Ls} cores={len(os.sched_getaffinity(0))}")
    started = time.perf_counter()
    per_L = []
    warm = {int(d): np.asarray(a, dtype=np.float64)
            for d, a in (cfg.get("warm_angles") or {}).items()}
    versions = {"python": platform.python_version(), "jax": jax.__version__,
                "tensorcircuit": getattr(tc, "__version__", "unknown"),
                "numpy": np.__version__}

    def write_manifest(cur=None):
        manifest = {
            "status": "ok", "cell": "hubbard-1d-lieb-wu--qcs", "run_id": spec["run_id"],
            "method_route": "dimer-reference number-conserving HVA VQE, exact "
                            "statevector via jax.lax.scan + rematerialization, "
                            "custom-VJP quadratic-form energy, L-BFGS-B",
            "backend": "jax-cpu", "dtype": "complex128", "versions": versions,
            "devices": [str(x) for x in jax.devices()],
            "cores": len(os.sched_getaffinity(0)),
            "per_L": per_L + ([cur] if cur is not None else []),
            "total_wall_s": time.perf_counter() - started,
        }
        (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    for L in Ls:
        res = run_one_L(L, cfg, warm, on_update=lambda cur: write_manifest(cur))
        per_L.append(res)
        write_manifest()
        b = res["best"]
        emit(f"PROGRESS completed L={L} best_depth={b['depth']} "
             f"e_per_site={b['energy_per_site']:.12g} "
             f"rel_err_thermo={b['rel_err_thermo']:.4e} "
             f"rel_err_finite={b['rel_err_finite'] if b['rel_err_finite'] is not None else 'n/a'} "
             f"wall_s={res['wall_s']:.1f}")


if __name__ == "__main__":
    main()
