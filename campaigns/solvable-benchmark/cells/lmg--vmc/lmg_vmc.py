#!/usr/bin/env python3
"""LMG variational Monte Carlo (NetKet / NQS) benchmark.

Model (harness oracle convention, .knowledge/solvable/lmg/ORACLE.md):

    H = -(J/N) S_x^2 - h S_z ,   S_a = (1/2) sum_i sigma^a_i   (collective / all-to-all)

Observable measured: e0_per_spin = <H>/N, compared to the exact tridiagonal
collective-block oracle (j = N/2 sector).

EFFICIENT CONSTRUCTION (the size lever).
  H is unitarily equivalent (relabel spin axes x<->z, a global rotation that
  preserves the spectrum) to the FULLY-CONNECTED TRANSVERSE-FIELD ISING model

    H' = -(J/(4N)) (sum_i sigma^z_i)^2 - (h/2) sum_i sigma^x_i
       = -J/4  -  (J/(2N)) sum_{i<j} sigma^z_i sigma^z_j  -  (h/2) sum_i sigma^x_i .

  In the computational z-basis the all-to-all coupling is now DIAGONAL and the
  only off-diagonal term is the single-site transverse field -> each config has
  N+1 connected configs (identity + N single flips), NOT O(N^2).  This is exactly
  NetKet's Ising operator on a Complete(N) graph with
        J_nk = -J/(2N),   h_nk = h/2,   plus a constant -J/4.
  E0(H') = E0(Ising) - J/4, and e0_per_spin = E0(H')/N (basis-independent).

  H' is stoquastic (all off-diagonal elements <= 0) -> the ground state is
  nodeless and positive in the z-basis (no sign problem), and permutation
  symmetric -> it is a function of the total magnetization m = sum_i sigma^z_i
  only.  Hence:
    * a REAL positive ansatz suffices (no phase to learn);
    * a PERMUTATION-INVARIANT ansatz psi(s)=g(m) is exact-capable with an
      N-independent parameter count -> SR is trivial and the frontier is set by
      the O(N) local energy, not by expressivity or optimization.

Ansatz choices:
  --ansatz symm : custom permutation-invariant MLP of the (normalized) total
                  magnetization m = mean_i sigma^z_i.  Exact-capable, O(1) params.
  --ansatz rbm  : plain NetKet RBM (cross-check; alpha*N^2 params).

Verification knobs:
  --bug_gate    : also build H' as a sparse matrix and exact-diagonalize
                  (scipy eigsh), print E0 both ways, confirm agreement with the
                  embedded oracle to ~1e-10 (only feasible for small N).
"""
import argparse
import json
import sys
import time

import numpy as np
from scipy.linalg import eigh_tridiagonal


# ----------------------------------------------------------------------------
# Embedded exact oracle (identical to .knowledge/solvable/lmg/oracle.py) so the
# script is self-contained and reproducible from a fresh checkout.
# ----------------------------------------------------------------------------
def oracle_e0_per_spin(N, J=1.0, h=0.5):
    j = N / 2.0
    m = np.arange(-j, j + 1)
    diag = -(J / N) * m ** 2
    mm = m[:-1]
    off = -(h / 2.0) * np.sqrt(j * (j + 1) - mm * (mm + 1))
    w = eigh_tridiagonal(diag, off, select="i", select_range=(0, 0))[0]
    return float(w[0] / N)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--N", type=int, required=True)
    p.add_argument("--h", type=float, default=0.5)
    p.add_argument("--J", type=float, default=1.0)
    p.add_argument("--ansatz", choices=["symmref", "symm", "rbm"], default="symmref")
    p.add_argument("--op", choices=["ising", "fused"], default="ising",
                   help="'ising' = generic NetKet Ising on the complete graph "
                        "(N+1 connected configs per sample). 'fused' = grouped "
                        "connected configs (3 per sample): all k up-flips share "
                        "one amplitude for a permutation-SYMMETRIC ansatz, so "
                        "E_loc is identical config-by-config (exact identity, "
                        "not an approximation). Sampler unchanged either way.")
    p.add_argument("--op_gate", action="store_true",
                   help="equality gate: expect(H_ising) and expect(H_fused) on "
                        "the same cached sample batch must agree to ~1e-9")
    p.add_argument("--alpha", type=int, default=2, help="RBM hidden density")
    p.add_argument("--features", type=int, default=32, help="symm MLP width")
    p.add_argument("--depth", type=int, default=2, help="symm MLP depth")
    p.add_argument("--n_samples", type=int, default=4096)
    p.add_argument("--n_chains", type=int, default=32)
    p.add_argument("--sweep_size", type=int, default=0,
                   help="Metropolis proposals between recorded samples; 0 = "
                        "NetKet default (= N). N/4 matches the m-random-walk "
                        "decorrelation length ((sigma_m*N/2)^2 = N/4 proposals); "
                        "honesty is checked via tau_corr/R_hat diagnostics, not "
                        "assumed.")
    p.add_argument("--n_iter", type=int, default=300)
    p.add_argument("--lr", type=float, default=0.05)
    p.add_argument("--lr_final", type=float, default=None,
                   help="if set, cosine-decay lr from --lr to this")
    p.add_argument("--diag_shift", type=float, default=0.01)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--dtype", choices=["real", "complex"], default="real")
    p.add_argument("--chunk_size", type=int, default=0, help="0 = no chunking")
    p.add_argument("--polarize", type=float, default=0.0,
                   help="init sampler chains with this up-spin fraction (near the "
                        "ordered peak m0=(1+f)/2*2-1); 0 = default random init. "
                        "Removes the O(N) chain-climb to the broken-symmetry peak.")
    p.add_argument("--n_samples_final", type=int, default=0,
                   help="0 = 4x n_samples for the final measurement")
    p.add_argument("--progress_every", type=int, default=10)
    p.add_argument("--bug_gate", action="store_true")
    p.add_argument("--init_params", default=None,
                   help="warm-start: load MLP params from this msgpack file "
                        "(shapes are N-independent for the symm ansatz)")
    p.add_argument("--save_params", default=None,
                   help="dump converged MLP params to this msgpack file")
    p.add_argument("--out", default="result.json")
    args = p.parse_args()

    t_start = time.time()
    N, J, h = args.N, args.J, args.h
    dt = np.float64 if args.dtype == "real" else np.complex128

    print(f"[setup] LMG VMC  N={N} J={J} h={h} ansatz={args.ansatz} "
          f"dtype={args.dtype} seed={args.seed}", flush=True)

    oracle = oracle_e0_per_spin(N, J, h)
    print(f"[oracle] e0_per_spin = {oracle:.12f}", flush=True)

    import netket as nk
    import jax
    import jax.numpy as jnp
    import flax.linen as fnn

    print(f"[env] netket {nk.__version__} jax {jax.__version__} "
          f"devices={jax.devices()}", flush=True)

    # ---- Hilbert space + fully-connected TFIM Hamiltonian (rotated LMG) ------
    hi = nk.hilbert.Spin(s=0.5, N=N)
    # H_ising = J_nk * sum_<ij> sz sz - h_nk * sum_i sx ; convention H = -h sx + J szsz
    J_nk = -J / (2.0 * N)
    h_nk = h / 2.0
    E_const = -J / 4.0  # H' = H_ising + E_const

    H_ising = None
    if args.op == "ising" or args.op_gate or args.bug_gate:
        # complete graph K_N: all N(N-1)/2 unordered pairs carry the all-to-all ZZ.
        # O(N^2) edge list -- only built when the generic operator is needed.
        iu = np.triu_indices(N, 1)
        edges = np.stack(iu, axis=1).tolist()
        t_g = time.time()
        graph = nk.graph.Graph(edges=edges)
        print(f"[graph] complete K_{N}: {len(edges)} edges "
              f"(built in {time.time() - t_g:.1f}s)", flush=True)
        H_ising = nk.operator.Ising(hilbert=hi, graph=graph, h=h_nk, J=J_nk)

    H_fused = None
    if args.op == "fused" or args.op_gate:
        from netket.operator import DiscreteJaxOperator

        @jax.tree_util.register_pytree_node_class
        class CollectiveIsing(DiscreteJaxOperator):
            """Matrix elements of Ising(hi, K_N, h_nk, J_nk) with the N single-flip
            connected configs GROUPED into 2 representatives: flipping any of the
            k up spins reaches configs with identical amplitude under a
            permutation-symmetric ansatz, so one representative with weight
            (-h_nk * k) is exact; likewise (-h_nk * (N-k)) for down flips. This is
            the standard symmetric-ansatz local-energy identity (cf. the cached
            update trick of Carleo-Troyer App. C) -- an exact identity, valid
            because the ansatz class is permutation-invariant by construction."""

            def __init__(self, hilbert, J2, hx):
                super().__init__(hilbert)
                self._J2 = float(J2)   # coeff of sum_{i<j} sz_i sz_j (diagonal)
                self._hx = float(hx)   # each single-flip mel = -hx

            @property
            def max_conn_size(self):
                return 3

            @property
            def dtype(self):
                return jnp.float64

            @property
            def is_hermitian(self):
                return True

            def get_conn_padded(self, x):
                Ns = x.shape[-1]
                s = jnp.sum(x, axis=-1)                  # (...,)
                k = 0.5 * (Ns + s)                       # number of up spins
                diag = self._J2 * 0.5 * (s * s - Ns)     # sum_{i<j} sz sz
                iup = jnp.argmax(x > 0, axis=-1)         # first up spin (0 if none)
                idn = jnp.argmax(x < 0, axis=-1)         # first down spin
                eye = jnp.eye(Ns, dtype=x.dtype)
                xup = x * (1.0 - 2.0 * eye[iup])         # that up spin flipped down
                xdn = x * (1.0 - 2.0 * eye[idn])         # that down spin flipped up
                xp = jnp.stack([x, xup, xdn], axis=-2)   # (..., 3, Ns)
                mels = jnp.stack(
                    [diag, -self._hx * k, -self._hx * (Ns - k)], axis=-1)
                return xp, mels

            def tree_flatten(self):
                return (), (self.hilbert, self._J2, self._hx)

            @classmethod
            def tree_unflatten(cls, aux, children):
                return cls(*aux)

        assert args.ansatz in ("symm", "symmref"), \
            "fused operator is exact only for a permutation-symmetric ansatz"
        H_fused = CollectiveIsing(hi, J_nk, h_nk)
        print(f"[op] fused collective operator: 3 connected configs/sample "
              f"(vs {N + 1} generic)", flush=True)

    H = H_ising if args.op == "ising" else H_fused

    # ---- optional exact-diagonalization bug gate ----------------------------
    if args.bug_gate:
        from scipy.sparse.linalg import eigsh
        sp = H_ising.to_sparse()
        w = eigsh(sp, k=1, which="SA", return_eigenvectors=False)
        e0_ed = (float(w[0]) + E_const) / N
        rel = abs(e0_ed - oracle) / abs(oracle)
        print(f"[bug_gate] exact-diag e0/N = {e0_ed:.12f}  oracle = {oracle:.12f}"
              f"  rel_err = {rel:.3e}", flush=True)
        assert rel < 1e-9, f"H construction mismatch vs oracle: rel_err={rel:.3e}"
        print("[bug_gate] PASS: rotated-TFIM construction == LMG oracle", flush=True)

    # ---- ansatz --------------------------------------------------------------
    import jax.scipy.special as jsp

    class SymmMLP(fnn.Module):
        """Permutation-invariant NQS: log psi = f(m), m = mean_i sigma^z_i.
        Small MLP; parameter count independent of N. Un-scaled output (O(1))."""
        features: int
        depth: int
        param_dtype: object

        @fnn.compact
        def __call__(self, x):
            m = jnp.sum(x, axis=-1, keepdims=True) / x.shape[-1]
            y = jnp.concatenate([m, m * m], axis=-1)
            for _ in range(self.depth):
                y = fnn.Dense(self.features, param_dtype=self.param_dtype)(y)
                y = jnp.tanh(y)
            return fnn.Dense(1, param_dtype=self.param_dtype)(y).squeeze(-1)

    class SymmRefMLP(fnn.Module):
        """Permutation-invariant NQS with the exact combinatorial (Dicke) reference:

            log psi(s) = -1/2 log C(N, k) + N * MLP([m, m^2]),  k = #up, m = mean sigma^z.

        The -1/2 log C(N,k) factor is the exact per-config normalization of a
        permutation-symmetric (Dicke) amplitude: it cancels the binomial density
        of states so that P(m) is uniform when MLP=0, removing the entropic pull
        to m=0 that otherwise makes the broken-symmetry ordering slow to optimize.
        The learned part is scaled by N because a symmetric per-config log-amplitude
        is extensive (log|c_k| ~ N phi(m)); phi is O(1) and N-transferable, so a
        converged small-N solution warm-starts any larger N. Sampling still runs
        over the full 2^N config space (MetropolisLocal); this is a symmetry-adapted
        ansatz, not a change of Hilbert space."""
        features: int
        depth: int
        param_dtype: object

        @fnn.compact
        def __call__(self, x):
            Nsite = x.shape[-1]
            s = jnp.sum(x, axis=-1)
            m = s / Nsite
            k = (Nsite + s) / 2.0
            logC = (jsp.gammaln(Nsite + 1.0) - jsp.gammaln(k + 1.0)
                    - jsp.gammaln(Nsite - k + 1.0))
            y = jnp.stack([m, m * m], axis=-1)
            for _ in range(self.depth):
                y = fnn.Dense(self.features, param_dtype=self.param_dtype)(y)
                y = jnp.tanh(y)
            y = fnn.Dense(1, param_dtype=self.param_dtype)(y).squeeze(-1)
            return -0.5 * logC + Nsite * y

    if args.ansatz == "rbm":
        model = nk.models.RBM(alpha=args.alpha, param_dtype=dt,
                              use_visible_bias=True)
    elif args.ansatz == "symm":
        model = SymmMLP(features=args.features, depth=args.depth, param_dtype=dt)
    else:
        model = SymmRefMLP(features=args.features, depth=args.depth, param_dtype=dt)

    # ---- sampler / variational state / optimizer ----------------------------
    sweep = args.sweep_size if args.sweep_size > 0 else None
    if sweep is not None:
        sampler = nk.sampler.MetropolisLocal(hi, n_chains=args.n_chains,
                                             sweep_size=sweep)
        print(f"[sampler] MetropolisLocal sweep_size={sweep} (default {N})",
              flush=True)
    else:
        sampler = nk.sampler.MetropolisLocal(hi, n_chains=args.n_chains)
    chunk = args.chunk_size if args.chunk_size > 0 else None
    vs = nk.vqs.MCState(sampler, model, n_samples=args.n_samples,
                        seed=args.seed, sampler_seed=args.seed + 1,
                        chunk_size=chunk)
    n_params = vs.n_parameters
    print(f"[ansatz] {args.ansatz}  n_parameters={n_params}", flush=True)

    # 1) warm-start the ansatz (ordered g(m)) from a converged smaller-N run
    if args.init_params:
        import flax
        with open(args.init_params, "rb") as f:
            vs.parameters = flax.serialization.from_bytes(vs.parameters, f.read())
        print(f"[warm-start] loaded {args.init_params}", flush=True)

    # 2) seed the Markov chains AT the broken-symmetry ferromagnetic peak. With an
    #    ordered ansatz |psi|^2 is peaked there, so the chains stay put instead of
    #    washing back to m=0; together this removes the O(N) chain-climb.
    if args.polarize > 0:
        ss = vs.sampler_state
        old = getattr(ss, "σ", None)
        old = ss.sigma if old is None else old
        rnd = jax.random.uniform(jax.random.PRNGKey(args.seed + 7), old.shape)
        cfg = jnp.where(rnd < args.polarize, 1, -1).astype(old.dtype)
        vs.sampler_state = ss.replace(**{"σ": cfg})
        print(f"[polarize] chains seeded at up-fraction {args.polarize} "
              f"(shape {tuple(cfg.shape)})", flush=True)

    if args.init_params or args.polarize > 0:
        e_init = vs.expect(H)
        print(f"[init] e0/N={float(np.real(e_init.mean)) / N + E_const / N:.8f} "
              f"(oracle {oracle:.8f}, R_hat {float(e_init.R_hat):.3f})", flush=True)

    if args.op_gate:
        # Same MCState, same cached sample batch -> E_loc must agree config-by-
        # config, so mean AND variance agree to float roundoff.
        eg_i = vs.expect(H_ising)
        eg_f = vs.expect(H_fused)
        mi, mf = float(np.real(eg_i.mean)), float(np.real(eg_f.mean))
        vi, vf = float(eg_i.variance), float(eg_f.variance)
        rel_m = abs(mi - mf) / max(abs(mi), 1e-30)
        rel_v = abs(vi - vf) / max(abs(vi), 1e-30)
        print(f"[op_gate] mean(ising)={mi:.12e} mean(fused)={mf:.12e} "
              f"rel_diff={rel_m:.3e}; var rel_diff={rel_v:.3e}", flush=True)
        assert rel_m < 1e-9 and rel_v < 1e-6, "fused-operator identity violated"
        print("[op_gate] PASS: fused == generic Ising on identical samples",
              flush=True)

    if args.lr_final is not None:
        import optax
        schedule = optax.cosine_decay_schedule(
            args.lr, args.n_iter, alpha=args.lr_final / args.lr)
        opt = nk.optimizer.Sgd(learning_rate=schedule)
    else:
        opt = nk.optimizer.Sgd(learning_rate=args.lr)
    sr = nk.optimizer.SR(diag_shift=args.diag_shift)
    driver = nk.driver.VMC(H, opt, variational_state=vs, preconditioner=sr)

    # ---- optimization loop with live progress -------------------------------
    history = []
    best = {"e0_per_spin": np.inf}
    timing = {"t_step1": None}

    def cb(step, logdata, dr):
        if step == 1:
            timing["t_step1"] = time.time()
        e = dr.state.expect(H)
        mean = float(np.real(e.mean)) + E_const
        e0ps = mean / N
        var = float(e.variance)
        rhat = float(e.R_hat) if e.R_hat is not None else float("nan")
        rel = abs(e0ps - oracle) / abs(oracle)
        history.append({"step": int(step), "e0_per_spin": e0ps,
                        "variance": var, "R_hat": rhat, "rel_err": rel})
        if e0ps < best["e0_per_spin"]:
            best.update({"e0_per_spin": e0ps, "variance": var,
                         "R_hat": rhat, "rel_err": rel, "step": int(step)})
        if step % args.progress_every == 0 or step == args.n_iter - 1:
            print(f"[step {step:4d}] e0/N={e0ps:.10f} rel_err={rel:.3e} "
                  f"var={var:.3e} R_hat={rhat:.4f}", flush=True)
        return True

    print(f"[run] n_iter={args.n_iter} n_samples={args.n_samples} "
          f"n_chains={args.n_chains} lr={args.lr} diag_shift={args.diag_shift}",
          flush=True)
    driver.run(n_iter=args.n_iter, callback=cb, show_progress=False)
    if timing["t_step1"] is not None and args.n_iter > 2:
        per_step = (time.time() - timing["t_step1"]) / (args.n_iter - 2)
        print(f"[rate] steady-state {per_step*1000:.1f} ms/step "
              f"(n_samples={args.n_samples}, {args.n_chains} chains)", flush=True)
    else:
        per_step = float("nan")

    # ---- final low-variance measurement -------------------------------------
    n_final = args.n_samples_final if args.n_samples_final > 0 else 4 * args.n_samples
    vs.n_samples = n_final
    ef = vs.expect(H)
    e0_final = (float(np.real(ef.mean)) + E_const) / N
    err_final = float(ef.error_of_mean) / N
    var_final = float(ef.variance)
    rhat_final = float(ef.R_hat) if ef.R_hat is not None else float("nan")
    tau_final = float(ef.tau_corr) if getattr(ef, "tau_corr", None) is not None \
        else float("nan")
    rel_final = abs(e0_final - oracle) / abs(oracle)
    elapsed = time.time() - t_start

    print(f"[final] e0_per_spin={e0_final:.12f} +/- {err_final:.2e}  "
          f"oracle={oracle:.12f}  rel_err={rel_final:.3e}  "
          f"var={var_final:.3e}  R_hat={rhat_final:.4f}  tau_corr={tau_final:.2f}  "
          f"n_samples_final={n_final}", flush=True)
    print(f"[time] wall={elapsed:.1f}s", flush=True)

    result = {
        "N": N, "J": J, "h": h, "ansatz": args.ansatz,
        "dtype": args.dtype, "seed": args.seed,
        "n_parameters": int(n_params),
        "n_samples": args.n_samples, "n_chains": args.n_chains,
        "n_iter": args.n_iter, "lr": args.lr, "diag_shift": args.diag_shift,
        "observable": "e0_per_spin",
        "value": e0_final, "error_of_mean": err_final,
        "oracle": oracle, "rel_err": rel_final,
        "variance": var_final, "R_hat": rhat_final, "tau_corr": tau_final,
        "n_samples_final": n_final,
        "sweep_size": sweep if sweep is not None else N,
        "op": args.op,
        "best_during_training": best,
        "wall_s": elapsed, "per_step_s": per_step,
        "netket_version": nk.__version__, "jax_version": jax.__version__,
    }
    with open(args.out, "w") as f:
        json.dump({"result": result, "history": history}, f, indent=2)
    print(f"[out] wrote {args.out}", flush=True)

    if args.save_params:
        import flax
        with open(args.save_params, "wb") as f:
            f.write(flax.serialization.to_bytes(vs.parameters))
        print(f"[out] saved params -> {args.save_params}", flush=True)


if __name__ == "__main__":
    main()
