#!/usr/bin/env python3
"""Variational MCRG for the square-lattice Ising model.

Implements Wu--Car bias-potential MCRG with the paper's b=3 majority map,
13 even and 5 odd operators, averaged SGD, and fine/coarse covariance
Jacobian.  All long loops are JAX-jitted; host-side chunks provide flushed
progress and incremental checkpoints suitable for Slurm monitoring.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import time
from pathlib import Path

os.environ.setdefault("JAX_ENABLE_X64", "true")

import jax
import jax.numpy as jnp
import numpy as np

jax.config.update("jax_enable_x64", True)


EVEN_SHAPES = (
    ((0, 0), (1, 0)),
    ((0, 0), (1, 1)),
    ((0, 0), (2, 0)),
    ((0, 0), (2, 1)),
    ((0, 0), (2, 2)),
    ((0, 0), (3, 0)),
    ((0, 0), (3, 1)),
    ((0, 0), (1, 0), (0, 1), (1, 1)),
    ((0, 0), (1, 1), (2, 0), (1, -1)),
    ((0, 0), (-1, 0), (1, 0), (0, 1)),
    ((0, 0), (-1, 0), (1, 0), (-1, 1)),
    ((0, 0), (0, 1), (1, 0), (-1, 1)),
    ((0, 0), (0, 1), (1, 0), (-1, -1)),
)

ODD_SHAPES = (
    ((0, 0),),
    ((0, 0), (0, -1), (-1, 0)),
    ((0, 0), (-1, 0), (1, 0)),
    ((0, 0), (1, -1), (-1, 0)),
    ((0, 0), (1, -1), (-1, -1)),
)


def canonical(shape):
    xmin = min(x for x, _ in shape)
    ymin = min(y for _, y in shape)
    return tuple(sorted((x - xmin, y - ymin) for x, y in shape))


def orbit(shape):
    variants = set()
    for reflect in (False, True):
        for rotation in range(4):
            transformed = []
            for x, y in shape:
                if reflect:
                    x = -x
                for _ in range(rotation):
                    x, y = -y, x
                transformed.append((x, y))
            variants.add(canonical(transformed))
    return tuple(sorted(variants))


EVEN_ORBITS = tuple(orbit(shape) for shape in EVEN_SHAPES)
ODD_ORBITS = tuple(orbit(shape) for shape in ODD_SHAPES)


def incidence_table(orbits):
    per_operator = []
    max_incidence = 0
    max_other = 0
    for shapes in orbits:
        entries = []
        for shape in shapes:
            for center in shape:
                entries.append(tuple((x - center[0], y - center[1]) for x, y in shape if (x, y) != center))
        per_operator.append(entries)
        max_incidence = max(max_incidence, len(entries))
        max_other = max(max_other, max((len(entry) for entry in entries), default=0))
    offsets = np.zeros((len(orbits), max_incidence, max_other, 2), dtype=np.int32)
    other_mask = np.zeros((len(orbits), max_incidence, max_other), dtype=bool)
    incidence_mask = np.zeros((len(orbits), max_incidence), dtype=bool)
    for operator, entries in enumerate(per_operator):
        for incidence, entry in enumerate(entries):
            incidence_mask[operator, incidence] = True
            for other, xy in enumerate(entry):
                offsets[operator, incidence, other] = xy
                other_mask[operator, incidence, other] = True
    return jnp.asarray(offsets), jnp.asarray(other_mask), jnp.asarray(incidence_mask)


EVEN_INCIDENCE = incidence_table(EVEN_ORBITS)


def operator_sums(spins, orbits):
    values = []
    for shapes in orbits:
        total = jnp.zeros(spins.shape[:-2], dtype=jnp.float64)
        for shape in shapes:
            product = jnp.ones_like(spins, dtype=jnp.int8)
            for dx, dy in shape:
                product = product * jnp.roll(spins, shift=(-dx, -dy), axis=(-2, -1))
            total = total + jnp.sum(product, axis=(-2, -1), dtype=jnp.float64)
        values.append(total)
    return jnp.stack(values, axis=-1)


def block_state(spins):
    walkers, size, _ = spins.shape
    coarse_size = size // 3
    block_sums = spins.reshape(walkers, coarse_size, 3, coarse_size, 3).sum(axis=(2, 4))
    return block_sums, jnp.where(block_sums > 0, 1, -1).astype(jnp.int8)


def local_deltas(spins, x, y, incidence):
    offsets, other_mask, incidence_mask = incidence
    size = spins.shape[-1]
    xs = (x + offsets[..., 0]) % size
    ys = (y + offsets[..., 1]) % size
    neighbors = spins[:, xs, ys]
    factors = jnp.where(other_mask[None, ...], neighbors, 1)
    products = jnp.prod(factors, axis=-1, dtype=jnp.int32)
    products = jnp.where(incidence_mask[None, ...], products, 0)
    return -2.0 * spins[:, x, y, None] * jnp.sum(products, axis=-1)


def make_sweep(size):
    sites = jnp.arange(size * size, dtype=jnp.int32)

    def sweep(spins, block_sums, coarse, fine_k, bias_j, key):
        randoms = jax.random.uniform(key, (size * size, spins.shape[0]), dtype=jnp.float64)

        def update(carry, site_random):
            current_spins, current_sums, current_coarse, accepted = carry
            site, uniform = site_random
            x, y = site // size, site % size
            bx, by = x // 3, y // 3
            spin = current_spins[:, x, y]
            fine_delta = local_deltas(current_spins, x, y, EVEN_INCIDENCE)
            proposed_sum = current_sums[:, bx, by] - 2 * spin
            proposed_coarse = jnp.where(proposed_sum > 0, 1, -1).astype(jnp.int8)
            coarse_changed = proposed_coarse != current_coarse[:, bx, by]
            coarse_delta = local_deltas(current_coarse, bx, by, EVEN_INCIDENCE)
            coarse_delta = coarse_delta * coarse_changed[:, None]
            delta_energy = -jnp.sum(fine_delta * fine_k[None, :], axis=1)
            delta_energy += jnp.sum(coarse_delta * bias_j[None, :], axis=1)
            take = (delta_energy <= 0.0) | (uniform < jnp.exp(-delta_energy))
            next_spins = current_spins.at[:, x, y].set(jnp.where(take, -spin, spin))
            next_sums = current_sums.at[:, bx, by].set(jnp.where(take, proposed_sum, current_sums[:, bx, by]))
            next_coarse = current_coarse.at[:, bx, by].set(jnp.where(take, proposed_coarse, current_coarse[:, bx, by]))
            return (next_spins, next_sums, next_coarse, accepted + take), None

        initial = (spins, block_sums, coarse, jnp.zeros(spins.shape[0], dtype=jnp.int32))
        final, _ = jax.lax.scan(update, initial, (sites, randoms))
        return final

    return jax.jit(sweep)


def make_optimization_chunk(size, sweeps_per_step):
    sweep = make_sweep(size)

    def chunk(state, fine_k, mu, keys, steps, reset_one, reset_two):
        def variational_step(carry, step_data):
            spins, block_sums, coarse, instant_j, running_sum, running_count = carry
            key, step = step_data
            bias_j = running_sum / running_count
            sweep_keys = jax.random.split(key, sweeps_per_step)

            def do_sweep(sweep_state, sweep_key):
                next_spins, next_sums, next_coarse, accepted = sweep(*sweep_state, fine_k, bias_j, sweep_key)
                return (next_spins, next_sums, next_coarse), jnp.sum(accepted)

            (spins, block_sums, coarse), accepted = jax.lax.scan(
                do_sweep, (spins, block_sums, coarse), sweep_keys
            )
            coarse_ops = operator_sums(coarse, EVEN_ORBITS)
            local_mean = jnp.mean(coarse_ops, axis=0)
            means = jax.lax.pmean(local_mean, "devices")
            local_second = coarse_ops.T @ coarse_ops / coarse_ops.shape[0]
            hessian = jax.lax.pmean(local_second, "devices") - jnp.outer(means, means)
            gradient = -means
            next_j = instant_j - mu * (gradient + hessian @ (instant_j - bias_j))
            should_reset = (step + 1 == reset_one) | (step + 1 == reset_two)
            next_sum = jnp.where(should_reset, next_j, running_sum + next_j)
            next_count = jnp.where(should_reset, 1.0, running_count + 1.0)
            diagnostics = (
                jnp.linalg.norm(gradient) / coarse.shape[-1] ** 2,
                jnp.sum(accepted) / (sweeps_per_step * size * size * spins.shape[0]),
                next_sum / next_count,
            )
            return (spins, block_sums, coarse, next_j, next_sum, next_count), diagnostics

        return jax.lax.scan(variational_step, state, (keys, steps))

    return jax.pmap(
        chunk,
        axis_name="devices",
        in_axes=(0, None, None, 0, None, None, None),
    )


def optimize_level(spins, fine_k, steps, sweeps_per_step, walkers, mu, seed, progress_every, label, trace):
    size = spins.shape[-1]
    devices = spins.shape[0]
    block_sums, coarse = jax.vmap(block_state)(spins)
    zeros = jnp.zeros((devices, len(EVEN_ORBITS)), dtype=jnp.float64)
    state = (spins, block_sums, coarse, zeros, zeros, jnp.ones(devices, dtype=jnp.float64))
    run_chunk = make_optimization_chunk(size, sweeps_per_step)
    started = time.monotonic()
    compiled_s = None
    last_progress = started
    root_key = jax.random.PRNGKey(seed)
    reset_one, reset_two = round(0.1 * steps), round(0.2 * steps)
    previous_j = np.zeros(len(EVEN_ORBITS))
    for begin in range(0, steps, progress_every):
        count = min(progress_every, steps - begin)
        root_key, chunk_key = jax.random.split(root_key)
        keys = jax.random.split(chunk_key, devices * count).reshape(devices, count, 2)
        indices = jnp.arange(begin, begin + count, dtype=jnp.int32)
        call_started = time.monotonic()
        state, diagnostics = run_chunk(state, jnp.asarray(fine_k), mu, keys, indices, reset_one, reset_two)
        jax.block_until_ready(state[0])
        call_s = time.monotonic() - call_started
        if compiled_s is None:
            compiled_s = call_s
        gradient = float(diagnostics[0][0, -1])
        acceptance = float(jnp.mean(diagnostics[1][:, -1]))
        current_j = np.asarray(diagnostics[2][0, -1])
        plateau_delta = float(np.linalg.norm(current_j - previous_j) / max(np.linalg.norm(current_j), 1e-12))
        previous_j = current_j
        now = time.monotonic()
        event = {
            "phase": label,
            "step": begin + count,
            "gradient_per_block_site": gradient,
            "acceptance": acceptance,
            "running_mean_rel_change": plateau_delta,
            "elapsed_s": now - started,
        }
        trace.append(event)
        print("PROGRESS " + json.dumps(event, sort_keys=True), flush=True)
        last_progress = now
    total_s = time.monotonic() - started
    bias_j = np.asarray(state[4][0] / state[5][0])
    return state[0], bias_j, total_s, float(compiled_s or 0.0), last_progress


def make_measurement_chunk(size):
    sweep = make_sweep(size)
    n_even, n_odd = len(EVEN_ORBITS), len(ODD_ORBITS)

    def chunk(state, fine_k, bias_j, keys):
        def measurement_step(carry, key):
            (
                spins, block_sums, coarse, count,
                sum_fe, sum_ce, sum_fo, sum_co,
                sum_ace, sum_bce, sum_aco, sum_bco,
                accepted,
            ) = carry
            spins, block_sums, coarse, accepted_sweep = sweep(spins, block_sums, coarse, fine_k, bias_j, key)
            fine_even = operator_sums(spins, EVEN_ORBITS)
            coarse_even = operator_sums(coarse, EVEN_ORBITS)
            fine_odd = operator_sums(spins, ODD_ORBITS)
            coarse_odd = operator_sums(coarse, ODD_ORBITS)
            return (
                spins, block_sums, coarse, count + 1.0,
                sum_fe + fine_even, sum_ce + coarse_even,
                sum_fo + fine_odd, sum_co + coarse_odd,
                sum_ace + jnp.einsum("wi,wj->wij", fine_even, coarse_even),
                sum_bce + jnp.einsum("wi,wj->wij", coarse_even, coarse_even),
                sum_aco + jnp.einsum("wi,wj->wij", fine_odd, coarse_odd),
                sum_bco + jnp.einsum("wi,wj->wij", coarse_odd, coarse_odd),
                accepted + accepted_sweep,
            ), None

        return jax.lax.scan(measurement_step, state, keys)

    return jax.pmap(chunk, in_axes=(0, None, None, 0))


def measure_jacobian(spins, fine_k, bias_j, sweeps, seed, progress_every, label, trace):
    devices, walkers_per_device, size, _ = spins.shape
    walkers = devices * walkers_per_device
    block_sums, coarse = jax.vmap(block_state)(spins)
    n_even, n_odd = len(EVEN_ORBITS), len(ODD_ORBITS)
    z_we = jnp.zeros((devices, walkers_per_device, n_even), dtype=jnp.float64)
    z_wo = jnp.zeros((devices, walkers_per_device, n_odd), dtype=jnp.float64)
    state = (
        spins, block_sums, coarse, jnp.zeros(devices, dtype=jnp.float64),
        z_we, z_we, z_wo, z_wo,
        jnp.zeros((devices, walkers_per_device, n_even, n_even), dtype=jnp.float64),
        jnp.zeros((devices, walkers_per_device, n_even, n_even), dtype=jnp.float64),
        jnp.zeros((devices, walkers_per_device, n_odd, n_odd), dtype=jnp.float64),
        jnp.zeros((devices, walkers_per_device, n_odd, n_odd), dtype=jnp.float64),
        jnp.zeros((devices, walkers_per_device), dtype=jnp.int64),
    )
    run_chunk = make_measurement_chunk(size)
    started = time.monotonic()
    root_key = jax.random.PRNGKey(seed)
    for begin in range(0, sweeps, progress_every):
        count = min(progress_every, sweeps - begin)
        root_key, chunk_key = jax.random.split(root_key)
        keys = jax.random.split(chunk_key, devices * count).reshape(devices, count, 2)
        state, _ = run_chunk(state, jnp.asarray(fine_k), jnp.asarray(bias_j), keys)
        jax.block_until_ready(state[0])
        event = {
            "phase": label,
            "sweeps_per_walker": begin + count,
            "acceptance": float(jnp.sum(state[-1]) / ((begin + count) * walkers * size * size)),
            "elapsed_s": time.monotonic() - started,
        }
        trace.append(event)
        print("PROGRESS " + json.dumps(event, sort_keys=True), flush=True)

    arrays = [np.asarray(value) for value in state]
    (
        spins, _, coarse, counts,
        sum_fe, sum_ce, sum_fo, sum_co,
        sum_ace, sum_bce, sum_aco, sum_bco, accepted,
    ) = arrays
    count = counts[0]
    sum_fe = sum_fe.reshape(walkers, n_even)
    sum_ce = sum_ce.reshape(walkers, n_even)
    sum_fo = sum_fo.reshape(walkers, n_odd)
    sum_co = sum_co.reshape(walkers, n_odd)
    sum_ace = sum_ace.reshape(walkers, n_even, n_even)
    sum_bce = sum_bce.reshape(walkers, n_even, n_even)
    sum_aco = sum_aco.reshape(walkers, n_odd, n_odd)
    sum_bco = sum_bco.reshape(walkers, n_odd, n_odd)
    accepted = accepted.reshape(walkers)
    mean_fe, mean_ce = sum_fe / count, sum_ce / count
    mean_fo, mean_co = sum_fo / count, sum_co / count
    a_even = sum_ace / count - np.einsum("wi,wj->wij", mean_fe, mean_ce)
    b_even = sum_bce / count - np.einsum("wi,wj->wij", mean_ce, mean_ce)
    a_odd = sum_aco / count - np.einsum("wi,wj->wij", mean_fo, mean_co)
    b_odd = sum_bco / count - np.einsum("wi,wj->wij", mean_co, mean_co)

    def sector_results(a, b, basis_sizes):
        output = {}
        for basis in basis_sizes:
            eigenvalues = []
            condition_numbers = []
            for walker in range(walkers):
                aa = a[walker, :basis, :basis]
                bb = b[walker, :basis, :basis]
                transform = np.linalg.lstsq(bb.T, aa.T, rcond=1e-10)[0].T
                values = np.linalg.eigvals(transform)
                eigenvalues.append(float(np.max(values.real)))
                condition_numbers.append(float(np.linalg.cond(bb)))
            eigenvalues = np.asarray(eigenvalues)
            exponent = np.log(np.abs(eigenvalues)) / math.log(3.0)
            output[str(basis)] = {
                "lambda_walkers": eigenvalues.tolist(),
                "lambda": float(np.mean(eigenvalues)),
                "lambda_sigma": float(np.std(eigenvalues, ddof=1) / math.sqrt(walkers)),
                "y_walkers": exponent.tolist(),
                "y": float(np.mean(exponent)),
                "y_sigma": float(np.std(exponent, ddof=1) / math.sqrt(walkers)),
                "condition_number_median": float(np.median(condition_numbers)),
            }
        return output

    return spins, {
        "even": sector_results(a_even, b_even, (5, 9, 13)),
        "odd": sector_results(a_odd, b_odd, (3, 5)),
        "bias_residual_per_block_site": float(np.max(np.abs(np.mean(mean_ce, axis=0))) / coarse.shape[-1] ** 2),
        "acceptance": float(np.sum(accepted) / (count * walkers * size * size)),
        "measurement_sweeps_per_walker": int(count),
        "measurement_sweeps_aggregate": int(count * walkers),
        "wall_s": time.monotonic() - started,
    }


def self_test():
    assert len(EVEN_ORBITS) == 13 and len(ODD_ORBITS) == 5
    assert len(EVEN_ORBITS[0]) == 2
    rng = np.random.default_rng(7)
    spins_np = rng.choice(np.array([-1, 1], dtype=np.int8), size=(2, 18, 18))
    spins = jnp.asarray(spins_np)
    before = np.asarray(operator_sums(spins, EVEN_ORBITS))
    for x, y in ((0, 0), (5, 7), (17, 17)):
        delta = np.asarray(local_deltas(spins, x, y, EVEN_INCIDENCE))
        flipped = spins_np.copy()
        flipped[:, x, y] *= -1
        after = np.asarray(operator_sums(jnp.asarray(flipped), EVEN_ORBITS))
        np.testing.assert_allclose(after - before, delta, rtol=0, atol=0)
    sums, coarse = block_state(spins)
    np.testing.assert_array_equal(np.asarray(coarse), np.sign(np.asarray(sums)))
    print("SELF_TEST ok operator_delta=exact block_map=exact", flush=True)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, required=True)
    parser.add_argument("--walkers", type=int, default=16)
    parser.add_argument("--steps", type=int, default=3000)
    parser.add_argument("--sweeps-per-step", type=int, default=20)
    parser.add_argument("--measurement-sweeps", type=int, default=62500, help="Per walker")
    parser.add_argument("--mu", type=float, default=5e-5)
    parser.add_argument("--kc", type=float, default=0.436)
    parser.add_argument("--seed", type=int, default=20260720)
    parser.add_argument("--progress-every", type=int, default=100)
    parser.add_argument("--measure-progress-every", type=int, default=2500)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--self-test-only", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    self_test()
    if args.self_test_only:
        return
    if args.size % 3:
        raise ValueError("L must be divisible by b=3")
    started = time.monotonic()
    print("RUNTIME " + json.dumps({
        "jax_version": jax.__version__,
        "devices": [str(device) for device in jax.devices()],
        "platform": platform.platform(),
        "python": platform.python_version(),
        "x64": bool(jax.config.jax_enable_x64),
    }, sort_keys=True), flush=True)
    config = vars(args).copy()
    config["output"] = str(config["output"])
    print("CONFIG " + json.dumps(config, sort_keys=True), flush=True)
    device_count = jax.local_device_count()
    if args.walkers % device_count:
        raise ValueError("walkers must be divisible by the JAX device count")
    key = jax.random.PRNGKey(args.seed)
    spins = jax.random.choice(
        key,
        jnp.asarray([-1, 1], dtype=jnp.int8),
        shape=(device_count, args.walkers // device_count, args.size, args.size),
    )
    trace = []
    bare_k = np.zeros(len(EVEN_ORBITS), dtype=np.float64)
    bare_k[0] = args.kc

    spins, k1, level1_s, compile_s, _ = optimize_level(
        spins, bare_k, args.steps, args.sweeps_per_step, args.walkers,
        args.mu, args.seed + 1, args.progress_every, "vrg-level-1", trace,
    )
    print("COUPLINGS " + json.dumps({"level": 1, "physical_k": k1.tolist()}), flush=True)
    spins, k2, level2_s, _, _ = optimize_level(
        spins, k1, args.steps, args.sweeps_per_step, args.walkers,
        args.mu, args.seed + 2, args.progress_every, "vrg-level-2", trace,
    )
    print("COUPLINGS " + json.dumps({"level": 2, "physical_k": k2.tolist()}), flush=True)
    spins, measurement = measure_jacobian(
        spins, k1, k2, args.measurement_sweeps, args.seed + 3,
        args.measure_progress_every, "jacobian-measurement", trace,
    )
    yt = measurement["even"]["13"]["y"]
    yt_sigma = measurement["even"]["13"]["y_sigma"]
    yh = measurement["odd"]["5"]["y"]
    yh_sigma = measurement["odd"]["5"]["y_sigma"]
    beta = (2.0 - yh) / yt
    beta_sigma = math.sqrt((yh_sigma / yt) ** 2 + ((2.0 - yh) * yt_sigma / yt ** 2) ** 2)
    total_s = time.monotonic() - started
    flips = args.walkers * args.size * args.size * (
        2 * args.steps * args.sweeps_per_step + args.measurement_sweeps
    )
    result = {
        "status": "ok",
        "config": config,
        "runtime": {
            "jax_version": jax.__version__,
            "devices": [str(device) for device in jax.devices()],
            "python": platform.python_version(),
            "x64": bool(jax.config.jax_enable_x64),
            "compile_and_first_chunk_s": compile_s,
            "vrg_level_1_s": level1_s,
            "vrg_level_2_s": level2_s,
            "total_s": total_s,
            "spin_flip_proposals": int(flips),
            "proposals_per_s": float(flips / total_s),
        },
        "renormalized_couplings": {"k1": k1.tolist(), "k2": k2.tolist()},
        "flow_rel_drift": float(np.linalg.norm(k2 - k1) / max(np.linalg.norm(k1), 1e-15)),
        "measurement": measurement,
        "observables": {
            "critical_temperature_estimate": {"value": 1.0 / args.kc, "sigma": None},
            "y_t": {"value": yt, "sigma": yt_sigma},
            "y_h": {"value": yh, "sigma": yh_sigma},
            "beta_exponent": {"value": beta, "sigma": beta_sigma},
        },
        "trace": trace,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(args.output.suffix + ".tmp")
    temporary.write_text(json.dumps(result, indent=2) + "\n")
    temporary.replace(args.output)
    print("RESULT " + json.dumps(result["observables"], sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
