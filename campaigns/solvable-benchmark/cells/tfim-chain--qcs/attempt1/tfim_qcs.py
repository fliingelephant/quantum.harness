#!/usr/bin/env python3
"""TensorCircuit-NG/JAX statevector VQE for the periodic critical TFIM."""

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


def emit(message):
    print(message, flush=True)


spec_path = pathlib.Path(os.environ["QCS_RUN_SPEC"])
spec = json.loads(spec_path.read_text())
cfg = spec["cells"][0]["params"]
run_dir = pathlib.Path(spec["run_dir"])
run_dir.mkdir(parents=True, exist_ok=True)

L = int(cfg["L"])
J = float(cfg.get("J", 1.0))
h = float(cfg.get("h", 1.0))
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

structures = []
weights = []
for i in range(L):
    structures.append(tc.quantum.xyz2ps({"z": [i, (i + 1) % L]}, n=L))
    weights.append(-J)
for i in range(L):
    structures.append(tc.quantum.xyz2ps({"x": [i]}, n=L))
    weights.append(-h)
mvp = tc.quantum.PauliStringSum2MVP(structures, weights)


def state(params):
    circuit = tc.Circuit(L)
    circuit.h(range(L))
    for layer in range(params.shape[0]):
        for i in range(L):
            circuit.exp1(
                i,
                (i + 1) % L,
                theta=params[layer, 0],
                unitary=tc.gates._zz_matrix,
            )
        for i in range(L):
            circuit.rx(i, theta=params[layer, 1])
    return circuit.state()


def energy_per_site(params):
    psi = state(params)
    return jnp.real(jnp.vdot(psi, mvp(psi))) / L


def initial_angles(depth, seed, continuation=None):
    rng = np.random.default_rng(seed)
    x = rng.uniform(-0.35, 0.35, size=(depth, 2))
    if continuation is not None:
        old = np.asarray(continuation)
        x[: old.shape[0]] = old
        x[old.shape[0] :] *= 0.05
    return x


emit(
    "PROGRESS setup "
    + json.dumps(
        {
            "L": L,
            "J": J,
            "h": h,
            "boundary": "PBC",
            "operator": "Pauli",
            "representation": "full-statevector",
            "backend": "jax",
            "dtype": "complex128",
            "contractor": "greedy",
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
pauli_mvp_check = None

for depth_index, depth in enumerate(depths):
    emit(f"PROGRESS depth-start L={L} depth={depth}")
    vg = jax.jit(jax.value_and_grad(energy_per_site))
    energy_jit = jax.jit(energy_per_site)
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
        compile_value, compile_grad = vg(jnp.asarray(x0))
        jax.block_until_ready(compile_grad)
        compile_s = time.perf_counter() - t0

        warm_times = []
        for _ in range(3):
            t0 = time.perf_counter()
            warm_value, warm_grad = vg(jnp.asarray(x0))
            jax.block_until_ready(warm_grad)
            warm_times.append(time.perf_counter() - t0)

        if gradient_check is None:
            flat = x0.ravel()
            eps = 1.0e-5
            xp = flat.copy()
            xm = flat.copy()
            xp[0] += eps
            xm[0] -= eps
            fd = float(
                (
                    energy_jit(jnp.asarray(xp.reshape(x0.shape)))
                    - energy_jit(jnp.asarray(xm.reshape(x0.shape)))
                )
                / (2 * eps)
            )
            ad = float(np.asarray(compile_grad).ravel()[0])
            gradient_check = {
                "parameter": 0,
                "epsilon": eps,
                "ad": ad,
                "finite_difference": fd,
                "abs_diff": abs(ad - fd),
            }
            emit("PROGRESS gradient-check " + json.dumps(gradient_check, sort_keys=True))

        iteration = [0]

        def scipy_value_grad(flat):
            value, grad = vg(jnp.asarray(flat.reshape(depth, 2)))
            jax.block_until_ready(grad)
            return float(value), np.asarray(grad, dtype=np.float64).ravel()

        def callback(flat):
            iteration[0] += 1
            if iteration[0] == 1 or iteration[0] % progress_every == 0:
                value = float(energy_jit(jnp.asarray(flat.reshape(depth, 2))))
                emit(
                    f"PROGRESS optimize L={L} depth={depth} seed={seed} "
                    f"iter={iteration[0]} e_per_site={value:.15g}"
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
        final_value, final_grad = vg(jnp.asarray(final_angles))
        jax.block_until_ready(final_grad)
        record = {
            "seed": seed,
            "energy_per_site": float(final_value),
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
            f"e_per_site={record['energy_per_site']:.15g} grad_norm={record['grad_norm']:.6g} "
            f"nit={record['iterations']} success={record['optimizer_success']}"
        )

    depth_best = min(depth_runs, key=lambda x: x["energy_per_site"])
    continuation = np.asarray(depth_best["angles"])
    depth_record = {"depth": depth, "runs": depth_runs, "best": depth_best}
    depth_records.append(depth_record)
    if best_overall is None or depth_best["energy_per_site"] < best_overall["energy_per_site"]:
        best_overall = {**depth_best, "depth": depth}

if L <= 8:
    params = jnp.asarray(best_overall["angles"])
    psi = state(params)
    e_terms = 0.0
    circuit = tc.Circuit(L, inputs=psi)
    for i in range(L):
        e_terms -= J * K.real(circuit.expectation_ps(z=[i, (i + 1) % L]))
        e_terms -= h * K.real(circuit.expectation_ps(x=[i]))
    e_terms = float(e_terms / L)
    pauli_mvp_check = {
        "pauli_term_energy_per_site": e_terms,
        "mvp_energy_per_site": best_overall["energy_per_site"],
        "abs_diff": abs(e_terms - best_overall["energy_per_site"]),
    }
    emit("PROGRESS pauli-mvp-check " + json.dumps(pauli_mvp_check, sort_keys=True))

deepest = depth_records[-1]
deepest_energies = [r["energy_per_site"] for r in deepest["runs"]]
depth_shift = None
if len(depth_records) > 1:
    depth_shift = abs(
        depth_records[-1]["best"]["energy_per_site"]
        - depth_records[-2]["best"]["energy_per_site"]
    )

manifest = {
    "status": "ok",
    "cell": "tfim-chain--qcs",
    "run_id": spec["run_id"],
    "L": L,
    "J": J,
    "h": h,
    "boundary": "PBC",
    "operator_convention": "Pauli",
    "method_route": "VQE with full-statevector forward simulation",
    "ansatz": "translation-invariant Hamiltonian variational circuit",
    "representation": "full-statevector",
    "backend": "jax-cpu",
    "dtype": "complex128",
    "contractor": "greedy",
    "observable": "Pauli-sum matrix-free energy per site",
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
    "deepest_seed_spread": max(deepest_energies) - min(deepest_energies),
    "last_depth_shift": depth_shift,
    "gradient_check": gradient_check,
    "pauli_mvp_check": pauli_mvp_check,
    "path_search_s": 0.0,
    "total_wall_s": time.perf_counter() - started,
}
(run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
emit(
    f"PROGRESS completed L={L} best_depth={best_overall['depth']} "
    f"e_per_site={best_overall['energy_per_site']:.15g} total_wall_s={manifest['total_wall_s']:.6f}"
)
