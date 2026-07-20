#!/usr/bin/env python3
"""TensorCircuit-NG/JAX variational free energy for the 2D classical Ising model."""

import json
import os
import pathlib
import platform
import time

import numpy as np
from scipy import optimize, special

os.environ.setdefault("JAX_ENABLE_X64", "true")
os.environ.setdefault("JAX_PLATFORM_NAME", "cpu")

import jax
import jax.numpy as jnp
import jax.scipy as jsp
import tensorcircuit as tc


def emit(message):
    print(message, flush=True)


spec_path = pathlib.Path(os.environ["QCS_RUN_SPEC"])
spec = json.loads(spec_path.read_text())
cfg = spec["cells"][0]["params"]
run_dir = pathlib.Path(spec["run_dir"])
run_dir.mkdir(parents=True, exist_ok=True)

L = int(cfg["L"])
N = L * L
T = float(cfg["T"])
J = float(cfg.get("J", 1.0))
depths = [int(x) for x in cfg["depths"]]
seeds = [int(x) for x in cfg["seeds"]]
maxiter = int(cfg["maxiter"])
progress_every = int(cfg.get("progress_every", 10))
warm_records = {}
if cfg.get("warm_manifest"):
    warm_manifest = json.loads(pathlib.Path(cfg["warm_manifest"]).read_text())
    for depth_record in warm_manifest["depth_records"]:
        for run_record in depth_record["runs"]:
            warm_records[(int(depth_record["depth"]), int(run_record["seed"]))] = np.asarray(
                run_record["angles"]
            )

K = tc.set_backend("jax")
tc.set_dtype("complex128")
tc.set_contractor("greedy")

bonds = []
for row in range(L):
    for col in range(L):
        site = row * L + col
        bonds.append((site, row * L + (col + 1) % L))
        bonds.append((site, ((row + 1) % L) * L + col))


def classical_energies():
    states = np.arange(1 << N, dtype=np.uint64)
    energy = np.zeros(states.shape, dtype=np.float64)
    for a, b in bonds:
        sa = 1.0 - 2.0 * ((states >> np.uint64(N - 1 - a)) & np.uint64(1))
        sb = 1.0 - 2.0 * ((states >> np.uint64(N - 1 - b)) & np.uint64(1))
        energy -= J * sa * sb
    return energy


energy_diagonal_np = classical_energies()
energy_diagonal = jnp.asarray(energy_diagonal_np)


def state(params):
    circuit = tc.Circuit(N)
    circuit.h(range(N))
    for layer in range(params.shape[0]):
        for a, b in bonds:
            circuit.exp1(a, b, theta=params[layer, 0], unitary=tc.gates._zz_matrix)
        for site in range(N):
            circuit.rx(site, theta=params[layer, 1])
    return circuit.state()


def thermodynamics(params):
    psi = state(params)
    probability = jnp.real(psi * jnp.conj(psi))
    normalization = jnp.sum(probability)
    probability = probability / normalization
    internal_energy = jnp.dot(probability, energy_diagonal) / N
    entropy_per_site = -jnp.sum(jsp.special.xlogy(probability, probability)) / N
    free_energy = internal_energy - T * entropy_per_site
    return free_energy, internal_energy, entropy_per_site, normalization


def objective(params):
    return thermodynamics(params)[0]


def initial_angles(depth, seed, continuation=None):
    rng = np.random.default_rng(seed)
    angles = rng.uniform(-0.25, 0.25, size=(depth, 2))
    if continuation is not None:
        old = np.asarray(continuation)
        keep = min(old.shape[0], depth)
        angles[:keep] = old[:keep]
        if depth > keep:
            angles[keep:] *= 0.05
    return angles


emit(
    "PROGRESS setup "
    + json.dumps(
        {
            "L": L,
            "N": N,
            "T": T,
            "J": J,
            "boundary": "square-torus-PBC",
            "bonds": len(bonds),
            "representation": "full-statevector",
            "backend": "jax",
            "dtype": "complex128",
            "contractor": "greedy",
            "objective": "variational-classical-free-energy",
            "devices": [str(x) for x in jax.devices()],
            "depths": depths,
            "seeds": seeds,
        },
        sort_keys=True,
    )
)

started = time.perf_counter()
depth_records = []
continuation = None
best_overall = None
gradient_check = None

for depth_index, depth in enumerate(depths):
    emit(f"PROGRESS depth-start L={L} N={N} depth={depth}")
    value_and_grad = jax.jit(jax.value_and_grad(objective))
    objective_jit = jax.jit(objective)
    thermo_jit = jax.jit(thermodynamics)
    depth_runs = []
    run_seeds = [seeds[0]] if depth_index < len(depths) - 1 else seeds

    for seed_index, seed in enumerate(run_seeds):
        warm = warm_records.get((depth, seed))
        if warm is None and seed_index == 0:
            warm = continuation
        x0 = initial_angles(depth, seed, warm)
        if (depth, seed) in warm_records:
            emit(f"PROGRESS optimizer-resume L={L} depth={depth} seed={seed}")

        t0 = time.perf_counter()
        compile_value, compile_grad = value_and_grad(jnp.asarray(x0))
        jax.block_until_ready(compile_grad)
        compile_s = time.perf_counter() - t0

        warm_times = []
        for _ in range(3):
            t0 = time.perf_counter()
            warm_value, warm_grad = value_and_grad(jnp.asarray(x0))
            jax.block_until_ready(warm_grad)
            warm_times.append(time.perf_counter() - t0)

        if gradient_check is None:
            flat = x0.ravel()
            epsilon = 1.0e-5
            xp = flat.copy()
            xm = flat.copy()
            xp[0] += epsilon
            xm[0] -= epsilon
            fd = float(
                (
                    objective_jit(jnp.asarray(xp.reshape(x0.shape)))
                    - objective_jit(jnp.asarray(xm.reshape(x0.shape)))
                )
                / (2.0 * epsilon)
            )
            ad = float(np.asarray(compile_grad).ravel()[0])
            gradient_check = {
                "parameter": 0,
                "epsilon": epsilon,
                "ad": ad,
                "finite_difference": fd,
                "abs_diff": abs(ad - fd),
            }
            emit("PROGRESS gradient-check " + json.dumps(gradient_check, sort_keys=True))

        iteration = [0]

        def scipy_value_grad(flat):
            value, grad = value_and_grad(jnp.asarray(flat.reshape(depth, 2)))
            jax.block_until_ready(grad)
            return float(value), np.asarray(grad, dtype=np.float64).ravel()

        def callback(flat):
            iteration[0] += 1
            if iteration[0] == 1 or iteration[0] % progress_every == 0:
                free_energy, internal_energy, entropy, _ = thermo_jit(
                    jnp.asarray(flat.reshape(depth, 2))
                )
                emit(
                    f"PROGRESS optimize L={L} depth={depth} seed={seed} iter={iteration[0]} "
                    f"free_energy_per_site={float(free_energy):.15g} "
                    f"internal_energy_per_site={float(internal_energy):.15g} "
                    f"entropy_per_site={float(entropy):.15g}"
                )

        t0 = time.perf_counter()
        result = optimize.minimize(
            scipy_value_grad,
            x0.ravel(),
            method="L-BFGS-B",
            jac=True,
            callback=callback,
            options={"maxiter": maxiter, "ftol": 1.0e-12, "gtol": 1.0e-8, "maxls": 30},
        )
        optimizer_s = time.perf_counter() - t0
        final_angles = result.x.reshape(depth, 2)
        final_value, final_grad = value_and_grad(jnp.asarray(final_angles))
        jax.block_until_ready(final_grad)
        free_energy, internal_energy, entropy, normalization = thermo_jit(
            jnp.asarray(final_angles)
        )
        jax.block_until_ready(normalization)
        record = {
            "seed": seed,
            "free_energy_per_site": float(free_energy),
            "internal_energy_per_site": float(internal_energy),
            "entropy_per_site": float(entropy),
            "normalization": float(normalization),
            "grad_norm": float(np.linalg.norm(np.asarray(final_grad))),
            "optimizer_success": bool(result.success),
            "optimizer_status": int(result.status),
            "optimizer_message": str(result.message),
            "iterations": int(result.nit),
            "function_evals": int(result.nfev),
            "compile_s": compile_s,
            "warm_value_grad_s": float(np.median(warm_times)),
            "optimizer_loop_s": optimizer_s,
            "angles": final_angles.tolist(),
        }
        depth_runs.append(record)
        emit(
            f"PROGRESS seed-done L={L} depth={depth} seed={seed} "
            f"free_energy_per_site={record['free_energy_per_site']:.15g} "
            f"internal_energy_per_site={record['internal_energy_per_site']:.15g} "
            f"grad_norm={record['grad_norm']:.6g} nit={record['iterations']} "
            f"success={record['optimizer_success']}"
        )

    depth_best = min(depth_runs, key=lambda x: x["free_energy_per_site"])
    continuation = np.asarray(depth_best["angles"])
    depth_record = {"depth": depth, "runs": depth_runs, "best": depth_best}
    depth_records.append(depth_record)
    if best_overall is None or depth_best["free_energy_per_site"] < best_overall["free_energy_per_site"]:
        best_overall = {**depth_best, "depth": depth}

deepest = depth_records[-1]
deepest_free_energies = [run["free_energy_per_site"] for run in deepest["runs"]]
last_depth_shift = None
if len(depth_records) > 1:
    last_depth_shift = abs(
        depth_records[-1]["best"]["free_energy_per_site"]
        - depth_records[-2]["best"]["free_energy_per_site"]
    )

pauli_diagonal_check = None
if L <= 3:
    psi = state(jnp.asarray(best_overall["angles"]))
    state_norm = float(K.real(K.sum(K.conj(psi) * psi)))
    circuit = tc.Circuit(N, inputs=psi)
    pauli_energy = 0.0
    for a, b in bonds:
        pauli_energy -= J * K.real(circuit.expectation_ps(z=[a, b]))
    pauli_energy = float(pauli_energy / (N * state_norm))
    pauli_diagonal_check = {
        "pauli_term_internal_energy_per_site": pauli_energy,
        "diagonal_internal_energy_per_site": best_overall["internal_energy_per_site"],
        "abs_diff": abs(pauli_energy - best_overall["internal_energy_per_site"]),
    }
    emit("PROGRESS pauli-diagonal-check " + json.dumps(pauli_diagonal_check, sort_keys=True))

finite_exact = None
if L <= 4:
    log_weights = -energy_diagonal_np / T
    log_z = float(special.logsumexp(log_weights))
    exact_probability = np.exp(log_weights - log_z)
    exact_internal_energy = float(np.dot(exact_probability, energy_diagonal_np) / N)
    finite_exact = {
        "logZ": log_z,
        "internal_energy_per_site": exact_internal_energy,
        "free_energy_per_site": -T * log_z / N,
    }
    emit("PROGRESS finite-exact " + json.dumps(finite_exact, sort_keys=True))

manifest = {
    "status": "ok",
    "cell": "ising-2d-onsager--qcs",
    "run_id": spec["run_id"],
    "L": L,
    "N": N,
    "T": T,
    "J": J,
    "boundary": "square-torus-PBC",
    "bond_count": len(bonds),
    "operator_convention": "classical s=+/-1 represented by Pauli Z eigenvalues",
    "method_route": "differentiable variational free-energy minimization with full-statevector forward simulation",
    "ansatz": "translation-invariant QAOA-like periodic ZZ/RX circuit from |+>",
    "representation": "full-statevector",
    "backend": "jax-cpu",
    "dtype": "complex128",
    "contractor": "greedy",
    "observable": "matrix-free diagonal Pauli-sum internal energy per site",
    "objective": "F/N = <H>/N - T*S(|psi|^2)/N",
    "gradient": "reverse-mode automatic differentiation",
    "jit_boundary": "full value-and-gradient objective",
    "optimizer": "L-BFGS-B",
    "versions": {
        "python": platform.python_version(),
        "jax": jax.__version__,
        "tensorcircuit": getattr(tc, "__version__", "unknown"),
        "numpy": np.__version__,
    },
    "devices": [str(x) for x in jax.devices()],
    "depth_records": depth_records,
    "best": best_overall,
    "deepest_seed_spread": max(deepest_free_energies) - min(deepest_free_energies),
    "last_depth_shift": last_depth_shift,
    "gradient_check": gradient_check,
    "pauli_diagonal_check": pauli_diagonal_check,
    "finite_exact": finite_exact,
    "path_search_s": 0.0,
    "total_wall_s": time.perf_counter() - started,
}
(run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
emit(
    f"PROGRESS completed L={L} N={N} best_depth={best_overall['depth']} "
    f"internal_energy_per_site={best_overall['internal_energy_per_site']:.15g} "
    f"total_wall_s={manifest['total_wall_s']:.6f}"
)
