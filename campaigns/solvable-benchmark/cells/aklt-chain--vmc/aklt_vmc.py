#!/usr/bin/env python3
"""Variational Monte Carlo (NetKet / NQS) for the spin-1 AKLT chain.

Model (matches .knowledge/solvable/aklt-chain/ORACLE.md and the ED/MPS cells exactly):

    H = sum_{i} [ S_i . S_{i+1} + (1/3) (S_i . S_{i+1})^2 ] ,   PBC (S_{L+1} == S_1)

spin-1 (d=3), J=1. This is the AKLT point: on each bond the local term equals
2 P_2 - 2/3 (P_2 = projector onto total spin 2), so the valence-bond-solid (VBS)
state -- an EXACT bond-dimension-2 MPS -- is the frustration-free ground state with

    E0 = -2 L / 3        =>    e0_per_site = E0 / L = -2/3   (exactly, every L, PBC).

VMC measures the variational energy E_theta = <psi_theta|H|psi_theta>, a variational
UPPER bound (E_theta >= E0), so the benchmark is

    rel_err = (E_vmc/L - (-2/3)) / (2/3) = (e_per_site + 2/3)/(2/3)  >= 0 .

Why AKLT is a friendly VMC target (cf. brief): the ground state is an exact chi=2 MPS
with correlation length xi = 1/ln3 ~ 0.91 sites (extremely short-range) and a unique,
gapped, translation-invariant SU(2)-singlet ground state on PBC. So the optimization
landscape is far friendlier than the toric code -- the honest wall is expected to be
COMPUTE (per-iteration cost + XLA compile growth with L), not landscape traps.

The bond operator B = Sx x Sx + Sy x Sy + Sz x Sz and B^2 are both rotationally
invariant AND symmetric under the i<->j site swap, so building them from explicit 3x3
spin-1 matrices in NetKet's own local basis reproduces the oracle Hamiltonian exactly,
independent of basis ordering. The `check` mode PROVES this (ED at small L == oracle).

Modes:
  * check : build H, exact-diagonalize small L (H.to_sparse + eigsh); confirm
            e0 = -2L/3, e0_per_site = -2/3, and the Haldane gap == the oracle. Bug gate.
  * vmc   : RBMSymm / RBMMultiVal neural quantum state + Metropolis sampler +
            Stochastic Reconfiguration; train and report e_per_site, rel_err vs -2/3,
            variance, error bar, R_hat, tau_corr, post-compile per-iteration rate.
"""
import argparse
import json
import os
import time

# --- double precision MUST be enabled before any jax array is created --------
os.environ.setdefault("NETKET_ENABLE_X64", "1")
os.environ.setdefault("JAX_ENABLE_X64", "1")
os.environ.setdefault("JAX_PLATFORM_NAME", "cpu")  # A40 GPUs on hpc2 lack cuDNN; CPU is safer

import numpy as np

# ----------------------------------------------------------------------------
# spin-1 local operators in NetKet's ascending local basis.
# NetKet Spin(s=1) local_states = [-2, 0, 2] = 2*S^z, so index 0<->S^z=-1,
# 1<->S^z=0, 2<->S^z=+1.  We build S^{x,y,z} in THIS ordering so the dense
# LocalOperator matrices are interpreted correctly by NetKet.  (The `check`
# mode ED is the final arbiter: it must reproduce the oracle -2L/3 and gap.)
# ----------------------------------------------------------------------------
_SQRT2 = np.sqrt(2.0)
# S^+ |m> = sqrt(2) |m+1>; in ascending index basis (0=-1,1=0,2=+1):
SP = np.array([[0, 0, 0], [_SQRT2, 0, 0], [0, _SQRT2, 0]], dtype=complex)  # S^+
SM = SP.conj().T                                                            # S^-
SX = 0.5 * (SP + SM)
SY = (SP - SM) / (2j)
SZ = np.diag([-1.0, 0.0, 1.0]).astype(complex)                             # S^z


def bond_matrix():
    """9x9 AKLT bond operator h = S_i.S_j + (1/3)(S_i.S_j)^2 (site-swap symmetric)."""
    B = np.kron(SX, SX) + np.kron(SY, SY) + np.kron(SZ, SZ)
    return B + (1.0 / 3.0) * (B @ B)


def build_hamiltonian(hi, L, pbc=True):
    """H = sum_bonds [ S_i.S_j + (1/3)(S_i.S_j)^2 ] as a NetKet LocalOperator."""
    import netket as nk
    hb = bond_matrix()
    nb = L if pbc else L - 1
    H = nk.operator.LocalOperator(hi, dtype=complex)
    for i in range(nb):
        H += nk.operator.LocalOperator(hi, hb, acting_on=[i, (i + 1) % L])
    return H


def translation_perms(L):
    """L cyclic shifts of the L chain sites (the PBC translation group)."""
    return np.array([[(i + d) % L for i in range(L)] for d in range(L)], dtype=np.int64)


# ----------------------------------------------------------------------------
# check mode -- exact-diagonalization bug gate (small L only)
# ----------------------------------------------------------------------------
def run_check(L):
    import netket as nk
    from scipy.sparse.linalg import eigsh
    hi = nk.hilbert.Spin(s=1, N=L)
    H = build_hamiltonian(hi, L, pbc=True)
    sp = H.to_sparse()
    k = min(6, sp.shape[0] - 1)
    ev = np.sort(eigsh(sp, k=k, which="SA", return_eigenvectors=False))
    e0 = float(ev[0])
    gsd = int(np.sum(ev - e0 < 1e-8))
    above = ev[ev - e0 > 1e-8]
    gap = float(above[0] - e0) if len(above) else 0.0
    # spin-1 sigmaz(hi,i) == 2 S^z ; verify normalization used for the szsz bonus
    sz0 = (nk.operator.spin.sigmaz(hi, 0) * 0.5).to_dense()
    res = {
        "L": L, "dim": int(sp.shape[0]), "mode": "check",
        "e0_total": e0, "e0_total_oracle": -2.0 * L / 3.0,
        "e0_per_site": e0 / L, "e0_per_site_oracle": -2.0 / 3.0,
        "e0_rel_err": abs(e0 - (-2.0 * L / 3.0)) / abs(2.0 * L / 3.0),
        "gsd": gsd, "gsd_oracle_pbc": 1,
        "gap": gap, "gap_oracle_L8": 0.6996982443588466,
        "sz_eigs": sorted(np.round(np.real(np.diag(sz0)), 6).tolist()),
        "lowest_energies": [float(x) for x in ev],
    }
    print("CHECK " + json.dumps(res), flush=True)
    return res


# ----------------------------------------------------------------------------
# vmc mode -- neural quantum state training
# ----------------------------------------------------------------------------
def build_model(args, L):
    import netket as nk
    dtype = np.complex128 if args.dtype == "complex" else np.float64
    if args.ansatz == "rbmsymm":
        perms = translation_perms(L)
        symm = nk.utils.HashableArray(perms)
        model = nk.models.RBMSymm(symmetries=symm, alpha=args.alpha, param_dtype=dtype,
                                  use_visible_bias=True, use_hidden_bias=True)
        label = f"RBMSymm(alpha={args.alpha},{args.dtype},|T|={len(perms)})"
    elif args.ansatz == "rbmmultival":
        model = nk.models.RBMMultiVal(alpha=args.alpha, n_classes=3, param_dtype=dtype,
                                      use_visible_bias=True, use_hidden_bias=True)
        label = f"RBMMultiVal(alpha={args.alpha},{args.dtype},n_classes=3)"
    else:
        model = nk.models.RBM(alpha=args.alpha, param_dtype=dtype,
                              use_visible_bias=True, use_hidden_bias=True)
        label = f"RBM(alpha={args.alpha},{args.dtype})"
    return model, label


def run_vmc(args):
    import netket as nk
    import jax
    import optax
    L = args.L
    E0 = -2.0 * L / 3.0
    e0_ps = -2.0 / 3.0
    print(f"[L={L}] jax devices={jax.devices()}  x64={jax.config.jax_enable_x64}", flush=True)

    # Hilbert: optional total_sz=0 constraint (exact GS sector; AKLT PBC GS is an
    # SU(2) singlet). MetropolisExchange conserves Sz and stays in that sector.
    if args.sector == "sz0":
        hi = nk.hilbert.Spin(s=1, N=L, total_sz=0.0)
    else:
        hi = nk.hilbert.Spin(s=1, N=L)
    H = build_hamiltonian(hi, L, pbc=True)
    graph = nk.graph.Chain(length=L, pbc=True)

    model, ansatz_label = build_model(args, L)

    sweep = args.sweep_mult * L if args.sweep_mult > 0 else None
    if args.sampler == "exchange":
        sampler = nk.sampler.MetropolisExchange(hi, graph=graph, d_max=args.d_max,
                                                n_chains=args.n_chains, sweep_size=sweep)
    elif args.sampler == "hamiltonian":
        sampler = nk.sampler.MetropolisHamiltonian(hi, hamiltonian=H, n_chains=args.n_chains,
                                                   sweep_size=sweep)
    else:
        sampler = nk.sampler.MetropolisLocal(hi, n_chains=args.n_chains, sweep_size=sweep)

    lr_final = args.lr_final if args.lr_final > 0 else args.lr
    holo = (args.dtype == "complex") and args.holomorphic

    seeds = [args.seed + i for i in range(args.n_seeds)]
    best = {"e": np.inf, "params": None, "step": -1, "seed": -1}
    per_seed = []
    hist = {"iter": [], "e_per_site": [], "rel_err": [], "variance": [], "wall": []}
    wall_total = 0.0
    compile_s = float("nan")
    vs = None
    shown = False
    escape_e = args.escape_thresh * L                 # winner criterion (total energy)

    for seed in seeds:
        if best["params"] is not None and best["e"] < escape_e:
            print(f"[L={L}] winner found (seed {best['seed']}, "
                  f"e/site={best['e']/L:+.6f}); skipping remaining seeds", flush=True)
            break
        vs = nk.vqs.MCState(sampler, model, n_samples=args.n_samples,
                            n_discard_per_chain=args.n_discard, seed=seed,
                            sampler_seed=seed + 1,
                            chunk_size=args.chunk_size if args.chunk_size > 0 else None)
        if not shown:
            print(f"[L={L}] n_parameters={vs.n_parameters}  ansatz={ansatz_label}  "
                  f"sampler={args.sampler} sector={args.sector} n_chains={args.n_chains} "
                  f"n_samples={args.n_samples} seeds={seeds}", flush=True)
            shown = True
        # lr schedule: optional warmup (init 0 -> peak) survives the early SR
        # blow-up when the random-init state sits far above the basin, then cosine
        # decay to lr_final. Warmup is the fix for the lr>=0.05 NaN at iter 0-25.
        if args.warmup_steps > 0:
            sched = optax.warmup_cosine_decay_schedule(
                init_value=args.lr * 0.02, peak_value=args.lr, warmup_steps=args.warmup_steps,
                decay_steps=args.n_iter, end_value=lr_final)
        elif lr_final < args.lr:
            sched = optax.cosine_decay_schedule(args.lr, decay_steps=args.n_iter, alpha=lr_final / args.lr)
        else:
            sched = args.lr
        if args.optimizer == "minsr":
            # minSR / neural-tangent-kernel SR: solves in the n_samples-dim space
            # (O(n_samples^2 * n_params)) instead of the QGT's n_params^3 -> the
            # large-size lever when n_params ~ 18.5 L^2 >> n_samples. mode auto-
            # selects jacobian_complex (real+imag, the cluster-stable non-holo path).
            if args.diag_shift_final > 0 and args.diag_shift_final < args.diag_shift:
                dshift = optax.cosine_decay_schedule(args.diag_shift, decay_steps=args.n_iter,
                                                     alpha=args.diag_shift_final / args.diag_shift)
            else:
                dshift = args.diag_shift
            driver = nk.driver.VMC_SR(H, nk.optimizer.Sgd(learning_rate=sched), diag_shift=dshift,
                                      variational_state=vs, use_ntk=True)
        elif args.optimizer == "adam":
            driver = nk.driver.VMC(H, nk.optimizer.Adam(learning_rate=sched), variational_state=vs)
        else:
            # diag_shift schedule: large early (regularizes the ill-conditioned QGT
            # when far from the basin -> no NaN), decayed small late (natural-gradient
            # speed near convergence). The fix for "stable-but-slow" constant shift.
            if args.diag_shift_final > 0 and args.diag_shift_final < args.diag_shift:
                dshift = optax.cosine_decay_schedule(args.diag_shift, decay_steps=args.n_iter,
                                                     alpha=args.diag_shift_final / args.diag_shift)
            else:
                dshift = args.diag_shift
            sr_kw = dict(diag_shift=dshift, holomorphic=holo)
            if args.diag_scale > 0:
                sr_kw["diag_scale"] = args.diag_scale     # shift ~ diag(S): conditions singular modes
            # QGT representation: RBMMultiVal params ~ 18.5 L^2, so a DENSE solve
            # (O(n_params^3)) caps the frontier ~L=20-24; ONTHEFLY is matrix-free
            # CG (O(n_params*n_samples*n_cg)) -> the large-size lever.
            if args.qgt == "onthefly":
                sr_kw["qgt"] = nk.optimizer.qgt.QGTOnTheFly
            elif args.qgt == "dense":
                sr_kw["qgt"] = nk.optimizer.qgt.QGTJacobianDense
            driver = nk.driver.VMC(H, nk.optimizer.Sgd(learning_rate=sched), variational_state=vs,
                                   preconditioner=nk.optimizer.SR(**sr_kw))
        hist = {"iter": [], "e_per_site": [], "rel_err": [], "variance": [], "wall": []}
        state = {"t0": time.time(), "t_prev": None, "t_compile": float("nan")}
        sbest = {"e": np.inf}
        dead = {"n": 0, "why": None}

        def cb(step, logdata, drv, _vs=vs, _seed=seed, _h=hist, _st=state, _sb=sbest, _dead=dead):
            e = logdata["Energy"]
            mean = float(np.real(e.Mean)) if np.ndim(e.Mean) == 0 else float(np.real(e.Mean[-1]))
            var = float(e.Variance) if np.ndim(e.Variance) == 0 else float(e.Variance[-1])
            now = time.time()
            if _st["t_prev"] is None:
                _st["t_compile"] = now - _st["t0"]
            else:
                _h["wall"].append(now - _st["t_prev"])
            _st["t_prev"] = now
            rel = (mean - E0) / abs(E0)
            _h["iter"].append(step); _h["e_per_site"].append(mean / L)
            _h["rel_err"].append(rel); _h["variance"].append(var)
            # EARLY ABORT 0 -- NaN/Inf: an SR step blew up (ill-conditioned QGT far
            # from the basin). Unrecoverable; abort this seed immediately instead of
            # grinding the remaining iters. The next seed / a lower lr can recover.
            if not (np.isfinite(mean) and np.isfinite(var)):
                _dead["n_nan"] = _dead.get("n_nan", 0) + 1
                if _dead["n_nan"] >= 3:
                    _dead["why"] = f"nan-blowup@it{step}"
                    print(f"[L={L},s{_seed}] ABORT it={step}: NaN/Inf energy (SR blow-up)", flush=True)
                    return False
                return True
            # EARLY ABORT -- exact-trap: variance ~ 0 far above E0 is an exact excited
            # eigenstate (zero gradient, unrecoverable). Rare for AKLT but cheap to guard.
            if var < args.abort_trap_var and rel > 0.05:
                _dead["n"] += 1
                if _dead["n"] >= args.abort_trap_iters:
                    _dead["why"] = f"exact-trap e/site={mean/L:+.4f}"
                    print(f"[L={L},s{_seed}] ABORT it={step}: eigenstate trap "
                          f"(e/site={mean/L:+.6f}, var={var:.1e})", flush=True)
                    return False
            else:
                _dead["n"] = 0
            eig_like = np.isfinite(mean) and (var / (L * L) < args.var_cap)
            physical = mean > E0 - 0.005 * abs(E0)         # reject sub-variational MC flukes
            if step >= args.warmup and eig_like and physical:
                if mean < _sb["e"]:
                    _sb["e"] = mean
                if mean < best["e"]:
                    best.update(e=mean, step=step, seed=_seed,
                                params=jax.tree_util.tree_map(lambda x: np.array(x), _vs.parameters))
            if step % args.progress_every == 0 or step == args.n_iter - 1:
                rate = np.median(_h["wall"][-args.progress_every:]) if _h["wall"] else float("nan")
                print(f"[L={L},s{_seed}] it={step:5d}  e/site={mean/L:+.6f}  rel_err={rel:.3e}  "
                      f"var={var:.3e}  s/it={rate:.3f}  gbest_e/site={best['e']/L:+.6f}", flush=True)
                if args.out and best["params"] is not None:
                    with open(args.out + ".partial", "w") as f:
                        json.dump({"L": L, "status": "partial", "step": int(step),
                                   "seed": int(best["seed"]), "value": best["e"] / L, "oracle": e0_ps,
                                   "rel_err": abs((best["e"] - E0) / abs(E0)),
                                   "best_step": int(best["step"]),
                                   "per_iter_s": float(np.median(_h["wall"])) if _h["wall"] else None}, f)
            return True

        t0 = time.time()
        driver.run(n_iter=args.n_iter, out=nk.logging.RuntimeLog(), callback=cb, show_progress=False)
        wall_total += time.time() - t0
        compile_s = state["t_compile"]
        sb = sbest["e"] / L if np.isfinite(sbest["e"]) else None
        per_seed.append({"seed": seed, "best_e_per_site": sb, "aborted": dead["why"]})
        print(f"[L={L},s{seed}] seed done ({dead['why'] or 'full run'}): best e/site={sb}  "
              f"global best e/site={best['e']/L:+.6f} (seed {best['seed']})", flush=True)

    # restore global best params, then final low-variance measurement with more samples.
    # after swapping parameters the persistent MC chains sit where the LAST seed left
    # them -- deep re-equilibration + dropped cache before the final measurement.
    if best["params"] is not None:
        vs.parameters = best["params"]
        print(f"[L={L}] restored global best from seed {best['seed']} it={best['step']} "
              f"(train e/site={best['e']/L:+.6f})", flush=True)
    vs.n_samples = args.n_samples_final
    vs.n_discard_per_chain = max(512, 8 * args.n_discard)
    vs.reset()
    ef = vs.expect(H)
    e_final = float(np.real(ef.Mean))
    var_final = float(ef.Variance)
    sigma_final = float(ef.error_of_mean)
    rhat = float(ef.R_hat) if ef.R_hat is not None else float("nan")
    tau = float(ef.tau_corr) if ef.tau_corr is not None else float("nan")
    eps_final = e_final / L
    rel_final = (e_final - E0) / abs(E0)

    # bonus: nearest-neighbour <S^z_0 S^z_1> (oracle thermodynamic-limit -4/9)
    szsz_r1 = None
    if args.measure_szsz:
        sz0 = nk.operator.spin.sigmaz(hi, 0) * 0.5
        sz1 = nk.operator.spin.sigmaz(hi, 1) * 0.5
        szsz_r1 = float(np.real(vs.expect(sz0 @ sz1).Mean))

    per_iter = float(np.median(hist["wall"])) if hist["wall"] else float("nan")
    res = {
        "L": L, "dim_note": f"3^{L}", "mode": "vmc",
        "software": "netket " + nk.__version__,
        "ansatz": ansatz_label, "n_parameters": int(vs.n_parameters),
        "sampler": args.sampler, "sector": args.sector, "n_chains": args.n_chains,
        "n_samples": args.n_samples, "n_samples_final": args.n_samples_final,
        "n_iter": args.n_iter, "lr": args.lr, "lr_final": lr_final,
        "diag_shift": args.diag_shift, "seed": args.seed,
        "n_seeds": args.n_seeds, "per_seed": per_seed, "best_seed": best["seed"],
        "observable": "e0_per_site (variational)",
        "value": eps_final, "oracle": e0_ps, "rel_err": abs(rel_final), "rel_err_signed": rel_final,
        "e_total": e_final, "e0_total_analytic": E0,
        "variance": var_final, "error_of_mean": sigma_final, "R_hat": rhat, "tau_corr": tau,
        "szsz_r1": szsz_r1, "szsz_r1_oracle": -4.0 / 9.0,
        "best_train_rel_err": abs((best["e"] - E0) / abs(E0)) if best["params"] is not None else None,
        "best_step": best["step"], "holomorphic": holo,
        "compile_s": compile_s, "wall_total_s": wall_total, "per_iter_s": per_iter,
        "history": {k: [float(x) for x in v] for k, v in hist.items()
                    if k in ("iter", "e_per_site", "rel_err", "variance")},
    }
    print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "history"}), flush=True)
    if args.out:
        with open(args.out, "w") as f:
            json.dump(res, f, indent=1)
        print(f"[L={L}] wrote {args.out}", flush=True)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--L", type=int, required=True)
    ap.add_argument("--mode", choices=["check", "vmc"], default="vmc")
    ap.add_argument("--alpha", type=int, default=2)
    ap.add_argument("--ansatz", choices=["rbm", "rbmsymm", "rbmmultival"], default="rbmsymm")
    ap.add_argument("--dtype", choices=["real", "complex"], default="complex")
    ap.add_argument("--sampler", choices=["local", "exchange", "hamiltonian"], default="exchange")
    ap.add_argument("--sector", choices=["full", "sz0"], default="sz0")
    ap.add_argument("--d-max", type=int, default=1, help="MetropolisExchange max exchange distance")
    ap.add_argument("--n-chains", type=int, default=16)
    ap.add_argument("--sweep-mult", type=int, default=0, help="sweep_size = mult*L (0 = NetKet default)")
    ap.add_argument("--n-samples", type=int, default=4096)
    ap.add_argument("--n-samples-final", type=int, default=16384)
    ap.add_argument("--n-discard", type=int, default=32)
    ap.add_argument("--n-iter", type=int, default=400)
    ap.add_argument("--optimizer", choices=["sr", "minsr", "adam"], default="sr")
    ap.add_argument("--lr", type=float, default=0.05)
    ap.add_argument("--lr-final", type=float, default=0.005, help="cosine target; >= --lr disables decay")
    ap.add_argument("--warmup-steps", type=int, default=0, help="lr warmup 0->peak (survives early SR blow-up)")
    ap.add_argument("--diag-shift", type=float, default=0.01)
    ap.add_argument("--diag-shift-final", type=float, default=0.0, help="if 0<val<diag-shift, cosine-decay the SR shift")
    ap.add_argument("--diag-scale", type=float, default=0.0, help="SR diag_scale (shift proportional to QGT diagonal)")
    ap.add_argument("--qgt", choices=["auto", "onthefly", "dense"], default="auto", help="SR QGT representation")
    ap.add_argument("--holomorphic", action="store_true", default=True)
    ap.add_argument("--no-holomorphic", dest="holomorphic", action="store_false")
    ap.add_argument("--warmup", type=int, default=30)
    ap.add_argument("--var-cap", type=float, default=0.05)
    ap.add_argument("--abort-trap-var", type=float, default=1e-12)
    ap.add_argument("--abort-trap-iters", type=int, default=12)
    ap.add_argument("--escape-thresh", type=float, default=-0.60, help="e/site basin (winner criterion)")
    ap.add_argument("--chunk-size", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n-seeds", type=int, default=1)
    ap.add_argument("--progress-every", type=int, default=20)
    ap.add_argument("--measure-szsz", action="store_true", default=False)
    ap.add_argument("--out", type=str, default="")
    a = ap.parse_args()
    if a.mode == "check":
        run_check(a.L)
    else:
        run_vmc(a)


if __name__ == "__main__":
    main()
