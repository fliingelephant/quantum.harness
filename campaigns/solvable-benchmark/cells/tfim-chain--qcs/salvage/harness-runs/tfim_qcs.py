#!/usr/bin/env python3
"""TensorCircuit-NG/JAX VQE ladder for the periodic critical TFIM."""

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


spec = json.loads(pathlib.Path(os.environ["QCS_RUN_SPEC"]).read_text())
cfg = spec["cells"][0]["params"]
run_dir = pathlib.Path(spec["run_dir"])
run_dir.mkdir(parents=True, exist_ok=True)

L = int(cfg["L"])
J = float(cfg.get("J", 1.0))
h = float(cfg.get("h", 1.0))
representation = cfg.get("representation", "mps")
depths = [int(x) for x in cfg["depths"]]
chis = [int(x) for x in cfg.get("chis", [0])]
seeds = [int(x) for x in cfg.get("seeds", [11])]
maxiter = int(cfg.get("maxiter", 180))
progress_every = int(cfg.get("progress_every", 10))
benchmark_only = bool(cfg.get("benchmark_only", False))
gradient_mode = cfg.get("gradient_mode", "reverse-ad")
optimizer_name = cfg.get("optimizer", "L-BFGS-B" if gradient_mode == "reverse-ad" else "Powell")
ansatz_boundary = cfg.get("ansatz_boundary", "periodic")
warm_records = {}
if cfg.get("warm_manifest"):
    warm_manifest = json.loads(pathlib.Path(cfg["warm_manifest"]).read_text())
    for item in warm_manifest["records"]:
        key = (int(item["chi"]), int(item["depth"]), int(item["seed"]))
        warm_records[key] = np.asarray(item["angles"])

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
mvp = tc.quantum.PauliStringSum2MVP(structures, weights) if representation == "statevector" else None


def circuit(params, chi):
    if representation == "mps":
        c = tc.MPSCircuit(L)
        c.set_split_rules({"max_singular_values": chi})
    else:
        c = tc.Circuit(L)
    for i in range(L):
        c.h(i)
    for layer in range(params.shape[0]):
        entangler_sites = range(L) if ansatz_boundary == "periodic" else range(L - 1)
        for i in entangler_sites:
            c.exp1(i, (i + 1) % L, theta=params[layer, 0], unitary=tc.gates._zz_matrix)
        for i in range(L):
            c.rx(i, theta=params[layer, 1])
    return c


def energy_per_site(params, chi):
    c = circuit(params, chi)
    if representation == "statevector":
        psi = c.state()
        return jnp.real(jnp.vdot(psi, mvp(psi))) / L
    energy = 0.0
    for i in range(L):
        energy -= J * K.real(c.expectation((tc.gates.z(), [i]), (tc.gates.z(), [(i + 1) % L])))
        energy -= h * K.real(c.expectation((tc.gates.x(), [i])))
    return energy / L


def initial_angles(depth, seed, continuation=None):
    rng = np.random.default_rng(seed)
    angles = rng.uniform(-0.35, 0.35, size=(depth, 2))
    if continuation is not None:
        n = min(depth, continuation.shape[0])
        angles[:n] = continuation[:n]
        angles[n:] *= 0.05
    return angles


emit("PROGRESS setup " + json.dumps({
    "L": L,
    "J": J,
    "h": h,
    "boundary": "PBC",
    "operator": "Pauli",
    "representation": representation,
    "backend": "jax",
    "dtype": "complex128",
    "contractor": "greedy",
    "devices": [str(x) for x in jax.devices()],
    "cpu_affinity": sorted(os.sched_getaffinity(0)),
    "depths": depths,
    "chis": chis,
    "seeds": seeds,
    "benchmark_only": benchmark_only,
    "gradient_mode": gradient_mode,
    "optimizer": optimizer_name,
    "ansatz_boundary": ansatz_boundary,
}, sort_keys=True))

started = time.perf_counter()
records = []
gradient_check = None
statevector_check = None

for chi in chis:
    continuation = None
    for depth_index, depth in enumerate(depths):
        emit(f"PROGRESS depth-start L={L} chi={chi} depth={depth}")
        objective = lambda params: energy_per_site(params, chi)
        energy_jit = jax.jit(objective)
        vg = jax.jit(jax.value_and_grad(objective)) if gradient_mode == "reverse-ad" else None
        run_seeds = [seeds[0]] if benchmark_only or depth_index < len(depths) - 1 else seeds
        depth_runs = []
        for seed in run_seeds:
            warm = warm_records.get((chi, depth, seed))
            if warm is None:
                candidates = [angles for (warm_chi, warm_depth, warm_seed), angles in warm_records.items() if warm_depth == depth and warm_seed == seed]
                warm = candidates[0] if candidates else continuation
            x0 = initial_angles(depth, seed, warm)
            t0 = time.perf_counter()
            if vg is None:
                compile_value = energy_jit(jnp.asarray(x0))
                jax.block_until_ready(compile_value)
                compile_grad = None
            else:
                compile_value, compile_grad = vg(jnp.asarray(x0))
                jax.block_until_ready(compile_grad)
            compile_s = time.perf_counter() - t0
            warm_times = []
            for _ in range(3):
                t0 = time.perf_counter()
                if vg is None:
                    warm_value = energy_jit(jnp.asarray(x0))
                    jax.block_until_ready(warm_value)
                else:
                    warm_value, warm_grad = vg(jnp.asarray(x0))
                    jax.block_until_ready(warm_grad)
                warm_times.append(time.perf_counter() - t0)

            if gradient_check is None and vg is not None:
                flat = x0.ravel()
                eps = 1.0e-5
                xp, xm = flat.copy(), flat.copy()
                xp[0] += eps
                xm[0] -= eps
                fd = float((energy_jit(jnp.asarray(xp.reshape(x0.shape))) - energy_jit(jnp.asarray(xm.reshape(x0.shape)))) / (2 * eps))
                ad = float(np.asarray(compile_grad).ravel()[0])
                gradient_check = {"parameter": 0, "epsilon": eps, "ad": ad, "finite_difference": fd, "abs_diff": abs(ad - fd)}
                emit("PROGRESS gradient-check " + json.dumps(gradient_check, sort_keys=True))

            if representation == "mps" and L <= 8 and statevector_check is None:
                # Build the same parameterized circuit explicitly as a dense statevector.
                dense = tc.Circuit(L)
                for i in range(L):
                    dense.h(i)
                for layer in range(depth):
                    entangler_sites = range(L) if ansatz_boundary == "periodic" else range(L - 1)
                    for i in entangler_sites:
                        dense.exp1(i, (i + 1) % L, theta=x0[layer, 0], unitary=tc.gates._zz_matrix)
                    for i in range(L):
                        dense.rx(i, theta=x0[layer, 1])
                psi = dense.state()
                exact_value = float(jnp.real(jnp.vdot(psi, tc.quantum.PauliStringSum2MVP(structures, weights)(psi))) / L)
                mps_value = float(compile_value)
                statevector_check = {"mps_energy_per_site": mps_value, "statevector_energy_per_site": exact_value, "abs_diff": abs(mps_value - exact_value)}
                emit("PROGRESS mps-statevector-check " + json.dumps(statevector_check, sort_keys=True))

            if benchmark_only:
                final_angles = x0
                final_value = compile_value
                final_grad = compile_grad
                result_success = True
                result_status = 0
                result_message = "benchmark-only"
                iterations = 0
                function_evals = 4
                optimizer_s = 0.0
            else:
                iteration = [0]

                def callback(flat):
                    iteration[0] += 1
                    if iteration[0] == 1 or iteration[0] % progress_every == 0:
                        value = float(energy_jit(jnp.asarray(flat.reshape(depth, 2))))
                        emit(f"PROGRESS optimize L={L} chi={chi} depth={depth} seed={seed} iter={iteration[0]} e_per_site={value:.15g}")

                t0 = time.perf_counter()
                if vg is None:
                    def scipy_value(flat):
                        value = energy_jit(jnp.asarray(flat.reshape(depth, 2)))
                        jax.block_until_ready(value)
                        return float(value)

                    if optimizer_name == "Nelder-Mead":
                        result = optimize.minimize(
                            scipy_value,
                            x0.ravel(),
                            method="Nelder-Mead",
                            callback=callback,
                            options={"maxiter": maxiter, "fatol": 1.0e-10, "xatol": 1.0e-8},
                        )
                    else:
                        result = optimize.minimize(
                            scipy_value,
                            x0.ravel(),
                            method="Powell",
                            callback=callback,
                            options={"maxiter": maxiter, "ftol": 1.0e-10, "xtol": 1.0e-8},
                        )
                else:
                    def scipy_value_grad(flat):
                        value, grad = vg(jnp.asarray(flat.reshape(depth, 2)))
                        jax.block_until_ready(grad)
                        return float(value), np.asarray(grad, dtype=np.float64).ravel()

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
                if vg is None:
                    final_value = energy_jit(jnp.asarray(final_angles))
                    jax.block_until_ready(final_value)
                    final_grad = None
                else:
                    final_value, final_grad = vg(jnp.asarray(final_angles))
                    jax.block_until_ready(final_grad)
                result_success = bool(result.success)
                result_status = int(result.status)
                result_message = str(result.message)
                iterations = int(result.nit)
                function_evals = int(result.nfev)

            record = {
                "chi": chi,
                "depth": depth,
                "seed": seed,
                "energy_per_site": float(final_value),
                "grad_norm": None if final_grad is None else float(np.linalg.norm(np.asarray(final_grad))),
                "optimizer_success": result_success,
                "optimizer_status": result_status,
                "optimizer_message": result_message,
                "iterations": iterations,
                "function_evals": function_evals,
                "compile_s": compile_s,
                "warm_value_grad_s": float(np.median(warm_times)),
                "optimizer_loop_s": optimizer_s,
                "angles": final_angles.tolist(),
            }
            depth_runs.append(record)
            records.append(record)
            emit(f"PROGRESS seed-done L={L} chi={chi} depth={depth} seed={seed} e_per_site={record['energy_per_site']:.15g} grad_norm={record['grad_norm']} nit={iterations} success={result_success}")
        continuation = np.asarray(min(depth_runs, key=lambda x: x["energy_per_site"])["angles"])

best = min(records, key=lambda x: x["energy_per_site"])
deepest = [r for r in records if r["chi"] == chis[-1] and r["depth"] == depths[-1]]
chi_best = {chi: min((r for r in records if r["chi"] == chi), key=lambda x: x["energy_per_site"]) for chi in chis}
chi_shift = None if len(chis) < 2 else abs(chi_best[chis[-1]]["energy_per_site"] - chi_best[chis[-2]]["energy_per_site"])
depth_best = {depth: min((r for r in records if r["depth"] == depth), key=lambda x: x["energy_per_site"]) for depth in depths}
depth_shift = None if len(depths) < 2 else abs(depth_best[depths[-1]]["energy_per_site"] - depth_best[depths[-2]]["energy_per_site"])

manifest = {
    "status": "ok",
    "cell": "tfim-chain--qcs",
    "run_id": spec["run_id"],
    "L": L,
    "J": J,
    "h": h,
    "boundary": "PBC",
    "operator_convention": "Pauli",
    "method_route": f"VQE with {representation} forward simulation",
    "ansatz": f"translation-invariant Hamiltonian variational circuit with {ansatz_boundary} entangler layer",
    "representation": representation,
    "backend": "jax-cpu",
    "dtype": "complex128",
    "contractor": "greedy",
    "observable": "Pauli-sum energy per site",
    "gradient": "reverse-mode automatic differentiation" if gradient_mode == "reverse-ad" else "Powell gradient-free after failed MPS AD check",
    "jit_boundary": "full value-and-gradient objective",
    "optimizer": optimizer_name,
    "versions": {"python": platform.python_version(), "jax": jax.__version__, "tensorcircuit": getattr(tc, "__version__", "unknown"), "numpy": np.__version__},
    "devices": [str(x) for x in jax.devices()],
    "cpu_affinity": sorted(os.sched_getaffinity(0)),
    "records": records,
    "best": best,
    "deepest_seed_spread": max(r["energy_per_site"] for r in deepest) - min(r["energy_per_site"] for r in deepest),
    "last_depth_shift": depth_shift,
    "last_chi_shift": chi_shift,
    "gradient_check": gradient_check,
    "statevector_check": statevector_check,
    "path_search_s": 0.0,
    "total_wall_s": time.perf_counter() - started,
}
(run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
emit(f"PROGRESS completed L={L} representation={representation} best_chi={best['chi']} best_depth={best['depth']} e_per_site={best['energy_per_site']:.15g} total_wall_s={manifest['total_wall_s']:.6f}")
