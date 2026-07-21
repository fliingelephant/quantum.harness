#!/usr/bin/env python3
"""Variational Monte Carlo (NetKet/NQS) for the toric code on an LxL square torus.

Model (matches .knowledge/solvable/toric-code/ORACLE.md and the ED cell exactly):

    H = - sum_v A_v - sum_p B_p ,   A_v = prod_{e in star(v)} sigma^x_e ,
                                    B_p = prod_{e in plaq(p)} sigma^z_e

Spin-1/2 qubits on the 2 L^2 edges of the torus; J = 1. The model is
FRUSTRATION-FREE (commuting stabilizers), so the ground state is the simultaneous
+1 eigenstate of every A_v and B_p and

    E0 = -(#stabilizers) = -2 L^2      =>   E0 / n_qubits = -1   (exactly, any L).

This is the ANALYTIC oracle for the VMC observable. VMC measures the variational
energy E_theta = <psi_theta|H|psi_theta> (a variational UPPER bound, E >= E0), so
the benchmark number is

    rel_err = (E_vmc - E0) / |E0| = (E_vmc + 2 L^2) / (2 L^2) = e_per_qubit + 1 .

The oracle's own outputs (gsd=4, gap_pair=4) are NOT VMC observables (VMC finds one
ground state; it carries no degeneracy count and no certified gap -- method-vmc
SKILL.md line 47). The energy route with its analytic oracle is the honest VMC
benchmark, exactly as the cell brief sanctions.

Why the toric code is a fair VMC target: its ground state is real, positive, and
equal-amplitude in the sigma^z (loop) basis (no sign problem), and an EXACT compact
RBM representation exists (Deng, Li & Das Sarma, PRB 96, 195145 (2017)). So a
neural quantum state can in principle reach E0 to machine precision; VMC measures
how close training from scratch gets, and how large L stays affordable.

Modes:
  * check : build H, exact-diagonalize small L (H.to_sparse + eigsh), confirm
            e0 = -2 L^2, e0/qubit = -1, gsd, gap == the oracle. Bug gate, no VMC.
  * vmc   : RBM neural quantum state + Metropolis sampler + Stochastic
            Reconfiguration; train and report e_per_qubit, rel_err vs -1, variance,
            error bar, R_hat, tau_corr, and the post-compile per-iteration rate.
"""
import argparse
import json
import os
import sys
import time

# --- double precision MUST be enabled before any jax array is created --------
os.environ.setdefault("NETKET_ENABLE_X64", "1")
os.environ.setdefault("JAX_ENABLE_X64", "1")
os.environ.setdefault("JAX_PLATFORM_NAME", "cpu")  # A40 GPUs on hpc2 lack cuDNN; CPU is safer

import numpy as np


# ----------------------------------------------------------------------------
# Geometry -- identical indexing to .knowledge/solvable/toric-code/oracle.py
# ----------------------------------------------------------------------------

def edge_index(x, y, d, L):
    """Edge = (site (x,y), direction d): d=0 horizontal (+x), d=1 vertical (+y)."""
    return 2 * ((y % L) * L + (x % L)) + d


def star_edges(x, y, L):
    """Four edges meeting at vertex (x,y): E/W horizontals, N/S verticals."""
    return [edge_index(x, y, 0, L),
            edge_index(x - 1, y, 0, L),
            edge_index(x, y, 1, L),
            edge_index(x, y - 1, 1, L)]


def plaquette_edges(x, y, L):
    """Four edges around the face whose SW corner is vertex (x,y)."""
    return [edge_index(x, y, 0, L),
            edge_index(x, y + 1, 0, L),
            edge_index(x, y, 1, L),
            edge_index(x + 1, y, 1, L)]


def stabilizer_strings(L):
    """Pauli strings (over n=2L^2 chars in {I,X,Z}) for all stars then plaquettes."""
    n = 2 * L * L
    strings = []
    for y in range(L):
        for x in range(L):
            s = ["I"] * n
            for e in star_edges(x, y, L):
                s[e] = "X"
            strings.append("".join(s))
    for y in range(L):
        for x in range(L):
            s = ["I"] * n
            for e in plaquette_edges(x, y, L):
                s[e] = "Z"
            strings.append("".join(s))
    return strings, n


def build_hamiltonian(hi, L):
    """H = -sum_v A_v - sum_p B_p as a NetKet PauliStrings operator."""
    import netket as nk
    strings, n = stabilizer_strings(L)
    weights = [-1.0] * len(strings)          # H = - sum A_v - sum B_p
    return nk.operator.PauliStrings(hi, strings, weights)


def translation_perms(L):
    """L^2 lattice translations as permutations of the 2L^2 edge indices.

    Translation by (dx,dy) maps edge (x,y,d) -> (x+dx, y+dy, d). This is the
    exact symmetry group of the toric-code ground state; feeding it to a
    symmetric ansatz (RBMSymm) shares one local filter across the whole lattice,
    which (a) collapses the size-growing saddle a plain RBM gets stuck on and
    (b) keeps the parameter count independent of L -- the large-size lever.
    """
    n = 2 * L * L
    perms = []
    for dy in range(L):
        for dx in range(L):
            p = np.empty(n, dtype=np.int64)
            for e in range(n):
                d = e % 2
                site = e // 2
                x, y = site % L, site // L
                p[e] = edge_index(x + dx, y + dy, d, L)
            perms.append(p)
    return np.array(perms)                   # (L*L, 2L^2)


# ----------------------------------------------------------------------------
# check mode -- exact-diagonalization bug gate (small L only)
# ----------------------------------------------------------------------------

def run_check(L):
    import netket as nk
    from scipy.sparse.linalg import eigsh
    n = 2 * L * L
    hi = nk.hilbert.Spin(s=0.5, N=n)
    H = build_hamiltonian(hi, L)
    sp = H.to_sparse()
    k = min(10, sp.shape[0] - 1)
    ev = np.sort(eigsh(sp, k=k, which="SA", return_eigenvectors=False))
    e0 = float(ev[0])
    gsd = int(np.sum(ev - e0 < 1e-8))
    above = ev[ev - e0 > 1e-8]
    gap = float(above[0] - e0) if len(above) else 0.0
    res = {
        "L": L, "n_qubits": n, "mode": "check",
        "e0": e0, "e0_analytic": -2.0 * L * L,
        "e0_per_qubit": e0 / n, "e0_per_qubit_oracle": -1.0,
        "gsd": gsd, "gsd_oracle": 4,
        "gap_pair": gap, "gap_oracle": 4.0,
        "lowest_energies": [float(x) for x in ev],
        "e0_rel_err": abs(e0 - (-2.0 * L * L)) / (2.0 * L * L),
    }
    print(json.dumps(res), flush=True)
    return res


# ----------------------------------------------------------------------------
# vmc mode -- neural quantum state training
# ----------------------------------------------------------------------------

def run_vmc(args):
    import netket as nk
    import jax
    import optax
    L = args.L
    n = 2 * L * L
    print(f"[L={L}] n_qubits={n}  jax devices={jax.devices()}  x64={jax.config.jax_enable_x64}",
          flush=True)

    hi = nk.hilbert.Spin(s=0.5, N=n)
    H = build_hamiltonian(hi, L)

    dtype = np.complex128 if args.dtype == "complex" else np.float64
    if args.ansatz == "rbmsymm":
        perms = translation_perms(L)
        symm = nk.utils.HashableArray(perms)   # Flax modules need hashable static attrs
        model = nk.models.RBMSymm(symmetries=symm, alpha=args.alpha, param_dtype=dtype,
                                  use_visible_bias=True, use_hidden_bias=True)
        ansatz_label = f"RBMSymm(alpha={args.alpha},{args.dtype},|T|={len(perms)})"
    else:
        model = nk.models.RBM(alpha=args.alpha, param_dtype=dtype,
                              use_visible_bias=True, use_hidden_bias=True)
        ansatz_label = f"RBM(alpha={args.alpha},{args.dtype})"

    # sweep_size: proposed moves between recorded samples. Default (n_sites) mixes
    # poorly near the flux-free toric-code ground state (single-flip acceptance
    # drops); a multiple decorrelates the sticky chains -> lower tau_corr / R_hat.
    sweep = args.sweep_mult * (2 * L * L) if args.sweep_mult > 0 else None
    if args.sampler == "hamiltonian":
        sampler = nk.sampler.MetropolisHamiltonian(hi, hamiltonian=H, n_chains=args.n_chains,
                                                   sweep_size=sweep)
    else:
        sampler = nk.sampler.MetropolisLocal(hi, n_chains=args.n_chains, sweep_size=sweep)

    # learning-rate schedule (seed-independent): aggressive early lr to escape the
    # -0.5 saddle, cosine-decayed to lr_final to prevent the SR overshoot that
    # otherwise collapses the state onto an excited stabilizer eigenstate.
    lr_final = args.lr_final if args.lr_final > 0 else args.lr
    holo = (args.dtype == "complex") and args.holomorphic
    e0_exact = -2.0 * L * L

    # Multiple seeds (method-vmc SKILL.md:51 remedy for non-convex local minima):
    # a run can lock into an excited eigenstate (var->0 at the WRONG energy, e.g.
    # e/qubit=-0.5, zero gradient => stuck). Running several seeds and keeping the
    # GLOBAL lowest-energy eigenstate-like state selects the ground-state seed
    # automatically (E0 is the minimum, so a converged seed beats a collapsed one).
    seeds = [args.seed + i for i in range(args.n_seeds)]
    best = {"e": np.inf, "params": None, "step": -1, "seed": -1}
    per_seed = []
    hist = {"iter": [], "e_per_qubit": [], "rel_err": [], "variance": [], "wall": []}
    wall_total = 0.0
    compile_s = float("nan")
    vs = None
    shown = False
    escape_e = args.escape_thresh * n            # winner criterion (total energy)

    for seed in seeds:
        # winner short-circuit: once a seed has escaped into the ground-state
        # basin, stop rolling dice — remaining walltime belongs to the final
        # measurement, not to more dead seeds.
        if best["params"] is not None and best["e"] < escape_e:
            print(f"[L={L}] winner found (seed {best['seed']}, "
                  f"e/qubit={best['e']/n:+.6f}); skipping remaining seeds", flush=True)
            break
        vs = nk.vqs.MCState(sampler, model, n_samples=args.n_samples,
                            n_discard_per_chain=args.n_discard, seed=seed,
                            sampler_seed=seed + 1,
                            chunk_size=args.chunk_size if args.chunk_size > 0 else None)
        if not shown:
            print(f"[L={L}] n_parameters={vs.n_parameters}  ansatz={ansatz_label}  "
                  f"sampler={args.sampler} n_chains={args.n_chains} n_samples={args.n_samples} "
                  f"seeds={seeds}", flush=True)
            shown = True
        sched = optax.cosine_decay_schedule(args.lr, decay_steps=args.n_iter,
                                            alpha=lr_final / args.lr) if lr_final < args.lr else args.lr
        driver = nk.driver.VMC(H, nk.optimizer.Sgd(learning_rate=sched), variational_state=vs,
                               preconditioner=nk.optimizer.SR(diag_shift=args.diag_shift, holomorphic=holo))
        hist = {"iter": [], "e_per_qubit": [], "rel_err": [], "variance": [], "wall": []}
        state = {"t0": time.time(), "t_prev": None, "t_compile": float("nan")}
        sbest = {"e": np.inf}
        dead = {"n": 0, "why": None}             # early-abort bookkeeping

        def cb(step, logdata, drv, _vs=vs, _seed=seed, _h=hist, _st=state, _sb=sbest,
               _dead=dead):
            e = logdata["Energy"]
            mean = float(np.real(e.Mean)) if np.ndim(e.Mean) == 0 else float(np.real(e.Mean[-1]))
            var = float(e.Variance) if np.ndim(e.Variance) == 0 else float(e.Variance[-1])
            now = time.time()
            if _st["t_prev"] is None:
                _st["t_compile"] = now - _st["t0"]
            else:
                _h["wall"].append(now - _st["t_prev"])
            _st["t_prev"] = now
            rel = (mean - e0_exact) / abs(e0_exact)
            _h["iter"].append(step); _h["e_per_qubit"].append(mean / n)
            _h["rel_err"].append(rel); _h["variance"].append(var)
            # EARLY ABORT 1 — exact-trap: variance ~ 0 far above E0 is an exact
            # excited stabilizer eigenstate; the gradient is identically zero and
            # no amount of iteration escapes (observed: e/qubit=-0.5, var~1e-70).
            if var < args.abort_trap_var and rel > 0.1:
                _dead["n"] += 1
                if _dead["n"] >= args.abort_trap_iters:
                    _dead["why"] = f"exact-trap e/q={mean/n:+.4f}"
                    print(f"[L={L},s{_seed}] ABORT at it={step}: exact excited "
                          f"eigenstate trap (e/qubit={mean/n:+.6f}, var={var:.1e})", flush=True)
                    return False
            else:
                _dead["n"] = 0
            # EARLY ABORT 2 — no-escape-by-K: evidence-calibrated (every observed
            # winner crossed e/qubit < escape_thresh by ~it=100); a seed still in a
            # crawl basin at K will not convert within a debug chunk.
            if args.escape_by > 0 and step == args.escape_by and mean > escape_e:
                _dead["why"] = f"no-escape-by-{args.escape_by} e/q={mean/n:+.4f}"
                print(f"[L={L},s{_seed}] ABORT at it={step}: not in GS basin "
                      f"(e/qubit={mean/n:+.6f} > {args.escape_thresh})", flush=True)
                return False
            eig_like = np.isfinite(mean) and (var / (n * n) < args.var_cap)
            # reject estimates below E0 (variational floor): a mean < E0 is an MC
            # ratio-estimator fluctuation, not a real state -- locking onto its
            # lucky-low params would restore a suboptimal wavefunction.
            physical = mean > e0_exact - 0.005 * abs(e0_exact)
            if step >= args.warmup and eig_like and physical:
                if mean < _sb["e"]:
                    _sb["e"] = mean
                if mean < best["e"]:
                    best.update(e=mean, step=step, seed=_seed,
                                params=jax.tree_util.tree_map(lambda x: np.array(x), _vs.parameters))
            if step % args.progress_every == 0 or step == args.n_iter - 1:
                rate = np.median(_h["wall"][-args.progress_every:]) if _h["wall"] else float("nan")
                print(f"[L={L},s{_seed}] it={step:5d}  e/qubit={mean/n:+.6f}  rel_err={rel:.3e}  "
                      f"var={var:.3e}  s/it={rate:.3f}  gbest_e/q={best['e']/n:+.6f}", flush=True)
                if args.out and best["params"] is not None:
                    with open(args.out + ".partial", "w") as f:
                        json.dump({"L": L, "n_qubits": n, "status": "partial", "step": int(step),
                                   "seed": int(best["seed"]), "value": best["e"] / n, "oracle": -1.0,
                                   "rel_err": abs((best["e"] - e0_exact) / abs(e0_exact)),
                                   "best_step": int(best["step"]),
                                   "per_iter_s": float(np.median(_h["wall"])) if _h["wall"] else None}, f)
            return True

        t0 = time.time()
        driver.run(n_iter=args.n_iter, out=nk.logging.RuntimeLog(), callback=cb, show_progress=False)
        wall_total += time.time() - t0
        compile_s = state["t_compile"]
        sb = sbest["e"] / n if np.isfinite(sbest["e"]) else None
        per_seed.append({"seed": seed, "best_e_per_qubit": sb, "aborted": dead["why"]})
        print(f"[L={L},s{seed}] seed done ({dead['why'] or 'full run'}): best e/qubit={sb}  "
              f"global best e/qubit={best['e']/n:+.6f} (seed {best['seed']})", flush=True)

    # restore global best params, then final low-variance measurement with more samples.
    # CRITICAL: after swapping parameters the persistent MC chains still sit where the
    # LAST seed's training left them — sampling the new |psi|^2 from stale positions
    # contaminated the bigmem L=5 final (var 19.4, rel_err 3.5e-2 vs train-best 1.0e-2).
    # Deep re-equilibration burn-in + dropped sample cache before measuring.
    if best["params"] is not None:
        vs.parameters = best["params"]
        print(f"[L={L}] restored global best from seed {best['seed']} it={best['step']} "
              f"(train e/qubit={best['e']/n:+.6f})", flush=True)
    vs.n_samples = args.n_samples_final
    vs.n_discard_per_chain = max(512, 8 * args.n_discard)
    vs.reset()                                  # drop cached samples; fresh burn-in
    ef = vs.expect(H)
    e_final = float(np.real(ef.Mean))
    var_final = float(ef.Variance)
    sigma_final = float(ef.error_of_mean)
    rhat = float(ef.R_hat) if ef.R_hat is not None else float("nan")
    tau = float(ef.tau_corr) if ef.tau_corr is not None else float("nan")
    epq_final = e_final / n
    rel_final = (e_final - e0_exact) / abs(e0_exact)

    per_iter = float(np.median(hist["wall"])) if hist["wall"] else float("nan")
    res = {
        "L": L, "n_qubits": n, "mode": "vmc",
        "software": "netket " + nk.__version__,
        "ansatz": ansatz_label, "n_parameters": int(vs.n_parameters),
        "sampler": args.sampler, "n_chains": args.n_chains,
        "n_samples": args.n_samples, "n_samples_final": args.n_samples_final,
        "n_iter": args.n_iter, "lr": args.lr, "diag_shift": args.diag_shift, "seed": args.seed,
        "n_seeds": args.n_seeds, "per_seed": per_seed, "best_seed": best["seed"],
        "observable": "e0_per_qubit (variational)",
        "value": epq_final, "oracle": -1.0, "rel_err": abs(rel_final),
        "rel_err_signed": rel_final,
        "e_total": e_final, "e0_analytic": e0_exact,
        "variance": var_final, "variance_per_qubit2": var_final / (n * n),
        "error_of_mean": sigma_final, "R_hat": rhat, "tau_corr": tau,
        "best_train_rel_err": abs((best["e"] - e0_exact) / abs(e0_exact)) if best["params"] is not None else None,
        "best_step": best["step"], "lr_final": lr_final, "holomorphic": holo,
        "compile_s": compile_s,
        "wall_total_s": wall_total, "per_iter_s": per_iter,
        "history": {k: [float(x) for x in v] for k, v in hist.items()
                    if k in ("iter", "e_per_qubit", "rel_err", "variance")},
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
    ap.add_argument("--ansatz", choices=["rbm", "rbmsymm"], default="rbm")
    ap.add_argument("--dtype", choices=["real", "complex"], default="complex")
    ap.add_argument("--sampler", choices=["local", "hamiltonian"], default="local")
    ap.add_argument("--n-chains", type=int, default=16)
    ap.add_argument("--sweep-mult", type=int, default=0,
                    help="sweep_size = sweep_mult * n_qubits (0 = NetKet default = n_qubits)")
    ap.add_argument("--n-samples", type=int, default=4096)
    ap.add_argument("--n-samples-final", type=int, default=16384)
    ap.add_argument("--n-discard", type=int, default=32)
    ap.add_argument("--n-iter", type=int, default=600)
    ap.add_argument("--lr", type=float, default=0.05)
    ap.add_argument("--lr-final", type=float, default=0.005,
                    help="cosine-decay lr target; set >= --lr to disable decay")
    ap.add_argument("--diag-shift", type=float, default=0.01)
    ap.add_argument("--holomorphic", action="store_true", default=True)
    ap.add_argument("--no-holomorphic", dest="holomorphic", action="store_false")
    ap.add_argument("--warmup", type=int, default=50,
                    help="ignore iterations before this for best-state tracking")
    ap.add_argument("--var-cap", type=float, default=0.02,
                    help="max energy variance / n_qubits^2 for a best-state candidate")
    ap.add_argument("--abort-trap-var", type=float, default=1e-12,
                    help="variance below this (with rel_err>0.1) marks an exact-eigenstate trap")
    ap.add_argument("--abort-trap-iters", type=int, default=10,
                    help="consecutive trap iterations before aborting the seed")
    ap.add_argument("--escape-by", type=int, default=0,
                    help="abort seed if e/qubit has not crossed escape-thresh by this iter (0=off)")
    ap.add_argument("--escape-thresh", type=float, default=-0.8,
                    help="e/qubit defining the ground-state basin (winner criterion)")
    ap.add_argument("--chunk-size", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n-seeds", type=int, default=1,
                    help="run this many seeds (base..base+n-1); keep the global best (collapse remedy)")
    ap.add_argument("--progress-every", type=int, default=20)
    ap.add_argument("--out", type=str, default="")
    a = ap.parse_args()

    if a.mode == "check":
        run_check(a.L)
    else:
        run_vmc(a)


if __name__ == "__main__":
    main()
