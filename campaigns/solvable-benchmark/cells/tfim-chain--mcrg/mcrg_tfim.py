#!/usr/bin/env python3
"""Variational MCRG for the critical TFIM through its 2D classical mapping."""

import argparse
import json
import math
import os
import platform
import time
from datetime import datetime, timezone

import jax
import jax.numpy as jnp
import numpy as np


PAIR_OFFSETS = ((1, 0), (0, 1), (1, 1), (1, -1), (2, 0), (0, 2), (2, 1))
RECTANGLES = ((1, 1), (2, 1), (1, 2), (2, 2), (3, 1), (1, 3))
ODD_TRIPLES = (
    ((1, 0), (-1, 0)),
    ((0, 1), (0, -1)),
    ((1, 0), (0, 1)),
    ((1, 0), (0, -1)),
)
N_EVEN = len(PAIR_OFFSETS) + len(RECTANGLES)
N_ODD = 1 + len(ODD_TRIPLES)
N_OP = N_EVEN + N_ODD


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def operators_one(spins):
    values = []
    for dx, dt in PAIR_OFFSETS:
        values.append(jnp.sum(spins * jnp.roll(spins, (-dx, -dt), axis=(0, 1))))
    for dx, dt in RECTANGLES:
        values.append(
            jnp.sum(
                spins
                * jnp.roll(spins, -dx, axis=0)
                * jnp.roll(spins, -dt, axis=1)
                * jnp.roll(jnp.roll(spins, -dx, axis=0), -dt, axis=1)
            )
        )
    values.append(jnp.sum(spins))
    for (ax, at), (bx, bt) in ODD_TRIPLES:
        values.append(
            jnp.sum(
                spins
                * jnp.roll(spins, (-ax, -at), axis=(0, 1))
                * jnp.roll(spins, (-bx, -bt), axis=(0, 1))
            )
        )
    return jnp.asarray(values, dtype=jnp.float32)


operators_walkers = jax.vmap(operators_one)


def delta_operators_one(coarse, x, t):
    """Exact change in every lattice-sum operator when coarse[x,t] flips."""
    c = coarse[x, t].astype(jnp.float32)
    lx, lt = coarse.shape

    def site(dx, dt):
        return coarse[(x + dx) % lx, (t + dt) % lt].astype(jnp.float32)

    values = []
    for dx, dt in PAIR_OFFSETS:
        values.append(-2.0 * c * (site(dx, dt) + site(-dx, -dt)))
    for dx, dt in RECTANGLES:
        others = (
            site(dx, 0) * site(0, dt) * site(dx, dt)
            + site(-dx, 0) * site(-dx, dt) * site(0, dt)
            + site(0, -dt) * site(dx, -dt) * site(dx, 0)
            + site(-dx, -dt) * site(0, -dt) * site(-dx, 0)
        )
        values.append(-2.0 * c * others)
    values.append(-2.0 * c)
    for (ax, at), (bx, bt) in ODD_TRIPLES:
        origins = ((0, 0), (-ax, -at), (-bx, -bt))
        total = 0.0
        for ox, ot in origins:
            points = ((ox, ot), (ox + ax, ot + at), (ox + bx, ot + bt))
            product = 1.0
            for px, pt in points:
                product = product * jnp.where(
                    (px == 0) & (pt == 0), 1.0, site(px, pt)
                )
            total = total + product
        values.append(-2.0 * c * total)
    return jnp.asarray(values, dtype=jnp.float32)


delta_operators_walkers = jax.vmap(delta_operators_one, in_axes=(0, None, None))


def initial_state(key, walkers, length, slices, block=3):
    key, subkey = jax.random.split(key)
    spins = jax.random.choice(subkey, jnp.asarray([-1, 1], dtype=jnp.int8), (walkers, length, slices))
    block_sum = spins.reshape(walkers, length // block, block, slices // block, block).sum((2, 4))
    coarse = jnp.where(block_sum > 0, 1, -1).astype(jnp.int8)
    return key, (spins, block_sum.astype(jnp.int16), coarse)


@jax.jit
def one_sweep(state, bias, key, ks, kt):
    spins, block_sum, coarse = state
    walkers, length, slices = spins.shape
    n_sites = length * slices
    key_offset, key_uniform = jax.random.split(key)
    offset = jax.random.randint(key_offset, (), 0, n_sites)
    uniforms = jax.random.uniform(key_uniform, (n_sites, walkers), dtype=jnp.float32)

    def update(i, carry):
        fine, sums, blocked = carry
        linear = (i + offset) % n_sites
        x, t = linear // slices, linear % slices
        bx, bt = x // 3, t // 3
        s = fine[:, x, t].astype(jnp.float32)
        neighbors_x = fine[:, (x - 1) % length, t] + fine[:, (x + 1) % length, t]
        neighbors_t = fine[:, x, (t - 1) % slices] + fine[:, x, (t + 1) % slices]
        delta_h = 2.0 * s * (ks * neighbors_x + kt * neighbors_t)
        proposed_sum = sums[:, bx, bt] - 2 * fine[:, x, t]
        old_coarse = blocked[:, bx, bt]
        proposed_coarse = jnp.where(proposed_sum > 0, 1, -1).astype(jnp.int8)
        changes_coarse = proposed_coarse != old_coarse
        delta_ops = delta_operators_walkers(blocked, bx, bt)
        delta_v = jnp.where(changes_coarse, delta_ops @ bias, 0.0)
        accept = jnp.log(uniforms[i]) < -delta_h - delta_v
        fine = fine.at[:, x, t].set(jnp.where(accept, -fine[:, x, t], fine[:, x, t]))
        sums = sums.at[:, bx, bt].set(jnp.where(accept, proposed_sum, sums[:, bx, bt]))
        blocked = blocked.at[:, bx, bt].set(jnp.where(accept, proposed_coarse, old_coarse))
        return fine, sums, blocked

    return jax.lax.fori_loop(0, n_sites, update, (spins, block_sum, coarse))


@jax.jit
def sample_twenty(state, bias, key, ks, kt):
    keys = jax.random.split(key, 20)

    def sweep(carry, sweep_key):
        updated = one_sweep(carry, bias, sweep_key, ks, kt)
        return updated, operators_walkers(updated[2])

    return jax.lax.scan(sweep, state, keys)


@jax.jit
def sample_one(state, bias, key, ks, kt):
    state = one_sweep(state, bias, key, ks, kt)
    return state, operators_walkers(state[2])


@jax.jit
def physical_observables(spins, h, x):
    spatial = jnp.mean(spins * jnp.roll(spins, -1, axis=1), axis=(1, 2))
    temporal = jnp.mean(spins * jnp.roll(spins, -1, axis=2), axis=(1, 2))
    energy = -spatial - h / jnp.tanh(2.0 * x) + h * temporal / jnp.sinh(2.0 * x)
    return spatial, temporal, energy


def covariance(x, y=None):
    y = x if y is None else y
    xc = x - x.mean(0)
    yc = y - y.mean(0)
    return xc.T @ yc / max(1, len(x) - 1)


def rg_exponents(fine_ops, coarse_ops, indices, block=3):
    a = covariance(fine_ops[:, indices], coarse_ops[:, indices])
    b = covariance(coarse_ops[:, indices])
    transform = (a @ np.linalg.pinv(b, rcond=1e-7)).T
    eigenvalues = np.linalg.eigvals(transform)
    leading = float(np.max(np.abs(eigenvalues)))
    exponent = math.log(leading) / math.log(block) if leading > 0 else float("nan")
    return leading, exponent, float(np.linalg.cond(b))


def blocking_sigma(block_means):
    if len(block_means) < 2:
        return float("nan")
    return float(np.std(block_means, ddof=1) / math.sqrt(len(block_means)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--L", type=int, required=True)
    parser.add_argument("--mode", choices=("smoke", "production"), required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--seed", type=int, default=20260719)
    parser.add_argument("--walkers", type=int, default=16)
    parser.add_argument("--beta-factor", type=float, default=4.0)
    parser.add_argument("--trotter-density", type=int, default=12)
    parser.add_argument("--min-opt-steps", type=int, default=1240)
    parser.add_argument("--max-opt-steps", type=int, default=3000)
    parser.add_argument("--thermal-sweeps", type=int, default=500)
    parser.add_argument("--measure-sweeps", type=int, default=1000)
    args = parser.parse_args()

    if args.L % 3:
        raise ValueError("L must be divisible by the b=3 majority block")
    beta = args.beta_factor * args.L
    slices = int(round(beta * args.trotter_density))
    if slices % 3:
        raise ValueError("Trotter slices must be divisible by b=3")
    delta_tau = beta / slices
    ks = np.float32(delta_tau)
    kt = np.float32(0.5 * math.log(1.0 / math.tanh(delta_tau)))
    if args.mode == "smoke":
        min_steps, max_steps = 12, 12
        thermal_sweeps, measure_sweeps = 12, 24
        active = np.asarray((0, 1, 2, 3, 7, 8, 13, 14), dtype=int)
        progress_every = 2
    else:
        min_steps, max_steps = args.min_opt_steps, args.max_opt_steps
        thermal_sweeps, measure_sweeps = args.thermal_sweeps, args.measure_sweeps
        active = np.arange(N_OP)
        progress_every = max(25, min_steps // 25)

    mu = 5e-5 if args.L <= 18 else (2e-5 if args.L <= 36 else 5e-6)
    key = jax.random.PRNGKey(args.seed + args.L)
    key, state = initial_state(key, args.walkers, args.L, slices)
    zeros = jnp.zeros(N_OP, dtype=jnp.float32)

    compile_start = time.perf_counter()
    key, subkey = jax.random.split(key)
    if args.mode == "production":
        state, _ = sample_twenty(state, zeros, subkey, ks, kt)
    else:
        state, _ = sample_one(state, zeros, subkey, ks, kt)
    jax.block_until_ready(state[0])
    compile_s = time.perf_counter() - compile_start
    warm_start = time.perf_counter()
    key, subkey = jax.random.split(key)
    state, _ = sample_one(state, zeros, subkey, ks, kt)
    jax.block_until_ready(state[0])
    warm_sweep_s = time.perf_counter() - warm_start
    flips_per_s = args.walkers * args.L * slices / warm_sweep_s
    print(
        f"PROGRESS backend={jax.default_backend()} devices={jax.devices()} compile_s={compile_s:.6f} "
        f"warm_sweep_s={warm_sweep_s:.6f} flips_per_s={flips_per_s:.6g}",
        flush=True,
    )

    j_instant = np.zeros(N_OP, dtype=np.float32)
    j_bar = np.zeros(N_OP, dtype=np.float32)
    running_sum = np.zeros(N_OP, dtype=np.float64)
    running_count = 0
    history = []
    final_samples = None
    opt_start = time.perf_counter()
    converged = False
    for step in range(1, max_steps + 1):
        key, subkey = jax.random.split(key)
        if args.mode == "production":
            state, ops = sample_twenty(state, jnp.asarray(j_bar), subkey, ks, kt)
        else:
            state, ops = sample_one(state, jnp.asarray(j_bar), subkey, ks, kt)
        samples = np.asarray(ops).reshape(-1, N_OP)
        final_samples = samples
        selected = samples[:, active]
        gradient = -selected.mean(0)
        hessian = covariance(selected).astype(np.float64)
        correction = gradient + hessian @ (j_instant[active] - j_bar[active])
        j_instant[active] -= (mu * correction).astype(np.float32)
        if step in (max(1, min_steps // 10), max(2, min_steps // 5)):
            running_sum[:] = 0.0
            running_count = 0
        running_sum += j_instant
        running_count += 1
        j_bar = (running_sum / running_count).astype(np.float32)
        history.append(j_bar.copy())

        window = max(2, min(10, min_steps // 2))
        if len(history) >= 2 * window:
            recent = np.mean(history[-window:], axis=0)
            previous = np.mean(history[-2 * window : -window], axis=0)
            plateau_drift = float(np.max(np.abs(recent[active] - previous[active])))
        else:
            plateau_drift = float("inf")
        gradient_per_site = float(np.linalg.norm(gradient) / (args.L // 3) / (slices // 3))
        if step % progress_every == 0 or step == 1:
            print(
                f"PROGRESS opt step={step}/{max_steps} grad_per_site={gradient_per_site:.6g} "
                f"plateau_drift={plateau_drift:.6g} max_abs_Jbar={np.max(np.abs(j_bar)):.6g}",
                flush=True,
            )
        if step >= min_steps and plateau_drift < 0.01 and gradient_per_site < 0.03:
            converged = True
            break

    opt_s = time.perf_counter() - opt_start
    print(
        f"PROGRESS optimization-complete steps={step} converged={str(converged).lower()} opt_s={opt_s:.6f}",
        flush=True,
    )

    # Fresh biased samples provide the fine/coarse correlations for the RG Jacobian.
    biased_fine = []
    biased_coarse = []
    biased_sweeps = 24 if args.mode == "smoke" else 200
    for sweep in range(1, biased_sweeps + 1):
        key, subkey = jax.random.split(key)
        state, coarse_ops = sample_one(state, jnp.asarray(j_bar), subkey, ks, kt)
        biased_coarse.append(np.asarray(coarse_ops))
        biased_fine.append(np.asarray(operators_walkers(state[0])))
    fine_ops = np.concatenate(biased_fine)
    coarse_ops = np.concatenate(biased_coarse)
    if args.mode == "smoke":
        even_full = active[active < N_EVEN]
        odd_full = active[active >= N_EVEN]
    else:
        even_full = np.arange(N_EVEN)
        odd_full = np.arange(N_EVEN, N_OP)
    lambda_t, y_t, cond_even = rg_exponents(fine_ops, coarse_ops, even_full)
    lambda_h, y_h, cond_odd = rg_exponents(fine_ops, coarse_ops, odd_full)
    if args.mode == "smoke":
        basis_shift = 0.0
    else:
        _, y_t_small, _ = rg_exponents(fine_ops, coarse_ops, np.arange(9))
        _, y_h_small, _ = rg_exponents(fine_ops, coarse_ops, np.arange(N_EVEN, N_EVEN + 3))
        basis_shift = max(abs(y_t - y_t_small), abs(y_h - y_h_small))
    print(
        f"PROGRESS jacobian y_t={y_t:.8g} y_h={y_h:.8g} basis_shift={basis_shift:.8g} "
        f"cond_even={cond_even:.6g} cond_odd={cond_odd:.6g}",
        flush=True,
    )

    # The physical energy is measured in the zero-bias (Swendsen-corner) ensemble.
    key, unbiased_state = initial_state(key, args.walkers, args.L, slices)
    for sweep in range(1, thermal_sweeps + 1):
        key, subkey = jax.random.split(key)
        unbiased_state, _ = sample_one(unbiased_state, zeros, subkey, ks, kt)
        if sweep % max(1, thermal_sweeps // 10) == 0:
            print(f"PROGRESS unbiased-thermal sweep={sweep}/{thermal_sweeps}", flush=True)
    energy_series = []
    spatial_series = []
    temporal_series = []
    for sweep in range(1, measure_sweeps + 1):
        key, subkey = jax.random.split(key)
        unbiased_state, _ = sample_one(unbiased_state, zeros, subkey, ks, kt)
        spatial, temporal, energy = physical_observables(unbiased_state[0], 1.0, delta_tau)
        energy_series.append(np.asarray(energy))
        spatial_series.append(np.asarray(spatial))
        temporal_series.append(np.asarray(temporal))
        if sweep % max(1, measure_sweeps // 20) == 0:
            partial = np.mean(energy_series)
            print(
                f"PROGRESS energy sweep={sweep}/{measure_sweeps} e0_partial={partial:.10g}",
                flush=True,
            )

    energies = np.asarray(energy_series)
    n_blocks = min(20, measure_sweeps)
    block_length = measure_sweeps // n_blocks
    trimmed = energies[: n_blocks * block_length]
    block_means = trimmed.reshape(n_blocks, block_length, args.walkers).mean((1, 2))
    energy = float(energies.mean())
    energy_sigma = blocking_sigma(block_means)
    spatial = float(np.mean(spatial_series))
    temporal = float(np.mean(temporal_series))
    print(
        f"PROGRESS run-complete e0={energy:.12g} sigma={energy_sigma:.6g} spatial={spatial:.8g} temporal={temporal:.8g}",
        flush=True,
    )

    output = {
        "status": "ok" if converged or args.mode == "smoke" else "not_converged",
        "cell": "tfim-chain--mcrg",
        "job_id": int(os.environ.get("SLURM_JOB_ID", 0)),
        "partition": os.environ.get("SLURM_JOB_PARTITION", "local"),
        "cpus": int(os.environ.get("SLURM_CPUS_PER_TASK", 1)),
        "node": os.environ.get("SLURMD_NODENAME", platform.node()),
        "started": os.environ.get("TFIM_MCRG_STARTED"),
        "ended": utcnow(),
        "mode": args.mode,
        "L": args.L,
        "beta": beta,
        "trotter_slices": slices,
        "delta_tau": delta_tau,
        "classical_couplings": {"K_spatial": float(ks), "K_temporal": float(kt)},
        "block": {"b": 3, "rule": "3x3 majority", "coarse_shape": [args.L // 3, slices // 3]},
        "basis": {"even": N_EVEN, "odd": N_ODD, "active": active.tolist()},
        "optimizer": {
            "variant": "Bach-Moulines averaged SGD",
            "mu": mu,
            "steps": step,
            "sweeps_per_step": 20 if args.mode == "production" else 1,
            "walkers": args.walkers,
            "plateau_drift": plateau_drift,
            "gradient_per_site": gradient_per_site,
            "converged": converged,
            "Jbar": [float(v) for v in j_bar],
            "Kprime": [float(-v) for v in j_bar],
        },
        "jacobian": {
            "lambda_thermal": lambda_t,
            "y_thermal": y_t,
            "lambda_magnetic": lambda_h,
            "y_magnetic": y_h,
            "basis_shift": basis_shift,
            "condition_even": cond_even,
            "condition_odd": cond_odd,
        },
        "energy": {
            "value": energy,
            "sigma": energy_sigma,
            "spatial_correlation": spatial,
            "temporal_correlation": temporal,
            "thermal_sweeps": thermal_sweeps,
            "measurement_sweeps": measure_sweeps,
        },
        "timing": {
            "compile_s": compile_s,
            "warm_sweep_s": warm_sweep_s,
            "flips_per_s": flips_per_s,
            "optimization_s": opt_s,
        },
        "jax": {
            "version": jax.__version__,
            "backend": jax.default_backend(),
            "devices": [str(device) for device in jax.devices()],
            "x64": bool(jax.config.jax_enable_x64),
            "python": platform.python_version(),
            "install_extra": os.environ.get("TFIM_MCRG_JAX_EXTRA", "cpu"),
            "loaded_modules": os.environ.get("LOADEDMODULES", ""),
        },
    }
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(output, handle, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
