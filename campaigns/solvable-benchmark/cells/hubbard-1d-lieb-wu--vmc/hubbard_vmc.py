#!/usr/bin/env python3
"""NetKet VMC size-ladder entrypoint for the half-filled periodic Hubbard chain."""

from __future__ import annotations

import json
import math
import os
import platform
import time
import traceback
from pathlib import Path

import jax
import netket as nk
import numpy as np


jax.config.update("jax_enable_x64", True)


def atomic_json(payload: dict, path: Path) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def real_float(value) -> float:
    return float(np.real(np.asarray(value)))


def finite_float(value) -> float | None:
    number = real_float(value)
    return number if math.isfinite(number) else None


spec_path = Path(os.environ["HARNESS_RUN_SPEC"])
spec = json.loads(spec_path.read_text())
cell_index = int(os.environ.get("SLURM_ARRAY_TASK_ID", "1")) - 1
cell = spec["cells"][cell_index]
params = cell["params"]
settings = {**spec.get("settings", {}), **cell.get("settings", {})}
run_dir = Path(spec["run_dir"])
output_dir = run_dir / "cells" / cell["cell_id"]
output_dir.mkdir(parents=True, exist_ok=True)
manifest_path = output_dir / "manifest.json"
partial_path = output_dir / "manifest.partial.json"

size = int(params["size"])
t_hop = float(settings["t"])
u_onsite = float(settings["U"])
alpha = int(settings["alpha"])
n_chains = int(settings["n_chains"])
n_samples = int(settings["n_samples"])
final_samples = int(settings["final_samples"])
n_iter = int(settings["n_iter"])
learning_rate = float(settings["learning_rate"])
diag_shift = float(settings["diag_shift"])
n_discard_per_chain = int(settings["n_discard_per_chain"])
sweep_multiplier = int(settings["sweep_multiplier"])
progress_every = int(settings["progress_every"])
seeds = [int(seed) for seed in settings["seeds"]]

started = time.time()
partial = {
    "status": "running",
    "cell_id": cell["cell_id"],
    "params": params,
    "settings": settings,
    "provenance": spec.get("provenance", {}),
    "started_unix": started,
    "seed_results": [],
}
atomic_json(partial, partial_path)

print(
    "SETUP "
    + json.dumps(
        {
            "size": size,
            "hamiltonian": "-t sum_i,sigma (cdag_i,sigma c_i+1,sigma + h.c.) + U sum_i n_i,up n_i,down",
            "boundary": "PBC",
            "t": t_hop,
            "U": u_onsite,
            "sector": {"N_up": size // 2, "N_down": size // 2},
            "ansatz": "complex RBM",
            "alpha": alpha,
            "sampler": "MetropolisFermionHop",
            "optimizer": "SGD+SR",
            "seeds": seeds,
        },
        sort_keys=True,
    ),
    flush=True,
)
print(
    "BACKEND "
    + json.dumps(
        {
            "python": platform.python_version(),
            "netket": nk.__version__,
            "jax": jax.__version__,
            "x64": bool(jax.config.jax_enable_x64),
            "devices": [str(device) for device in jax.devices()],
        },
        sort_keys=True,
    ),
    flush=True,
)

try:
    graph = nk.graph.Chain(length=size, pbc=True)
    hilbert = nk.hilbert.SpinOrbitalFermions(
        n_orbitals=size,
        s=0.5,
        n_fermions_per_spin=(size // 2, size // 2),
    )
    hamiltonian = nk.operator.FermiHubbardJax(
        hilbert,
        graph=graph,
        t=t_hop,
        U=u_onsite,
    )

    seed_results = []
    for seed_index, seed in enumerate(seeds, start=1):
        seed_started = time.time()
        print(
            f"PROGRESS size={size} seed={seed} phase=compile seed_index={seed_index}/{len(seeds)}",
            flush=True,
        )
        model = nk.models.RBM(alpha=alpha, param_dtype=complex)
        sampler = nk.sampler.MetropolisFermionHop(
            hilbert,
            graph=graph,
            d_max=1,
            spin_symmetric=True,
            n_chains=n_chains,
            sweep_size=sweep_multiplier * size,
        )
        variational_state = nk.vqs.MCState(
            sampler,
            model,
            n_samples=n_samples,
            n_discard_per_chain=n_discard_per_chain,
            seed=seed,
            sampler_seed=seed + 1_000_003,
        )
        optimizer = nk.optimizer.Sgd(learning_rate=learning_rate)
        driver = nk.VMC(
            hamiltonian,
            optimizer,
            variational_state=variational_state,
            preconditioner=nk.optimizer.SR(diag_shift=diag_shift),
        )
        progress = []

        def report_progress(step, log_data, _driver):
            stats = log_data["Energy"]
            record = {
                "iteration": int(step),
                "energy_per_site": real_float(stats.mean) / size,
                "sigma_per_site": real_float(stats.error_of_mean) / size,
                "variance_per_site": real_float(stats.variance) / size,
            }
            progress.append(record)
            if int(step) % progress_every == 0 or int(step) + 1 == n_iter:
                print(
                    "PROGRESS "
                    + " ".join(
                        [
                            f"size={size}",
                            f"seed={seed}",
                            f"iter={int(step) + 1}/{n_iter}",
                            f"e0_per_site={record['energy_per_site']:.12g}",
                            f"sigma_per_site={record['sigma_per_site']:.6g}",
                            f"variance_per_site={record['variance_per_site']:.6g}",
                        ]
                    ),
                    flush=True,
                )
                partial["active_seed"] = seed
                partial["latest_progress"] = record
                atomic_json(partial, partial_path)
            return True

        runtime_log = nk.logging.RuntimeLog()
        driver.run(
            n_iter=n_iter,
            out=runtime_log,
            callback=report_progress,
            show_progress=False,
        )
        variational_state.n_samples = final_samples
        final_stats = variational_state.expect(hamiltonian)
        acceptance = getattr(variational_state.sampler_state, "acceptance", None)
        result = {
            "seed": seed,
            "energy": real_float(final_stats.mean),
            "energy_per_site": real_float(final_stats.mean) / size,
            "sigma": real_float(final_stats.error_of_mean),
            "sigma_per_site": real_float(final_stats.error_of_mean) / size,
            "variance": real_float(final_stats.variance),
            "variance_per_site": real_float(final_stats.variance) / size,
            "r_hat": finite_float(final_stats.R_hat),
            "tau_corr": finite_float(final_stats.tau_corr),
            "acceptance": finite_float(acceptance) if acceptance is not None else None,
            "parameter_count": int(variational_state.n_parameters),
            "wall_s": time.time() - seed_started,
            "initial_energy_per_site": progress[0]["energy_per_site"],
            "initial_variance_per_site": progress[0]["variance_per_site"],
            "last_training_energy_per_site": progress[-1]["energy_per_site"],
            "tail_drift_per_site": abs(
                progress[-1]["energy_per_site"]
                - progress[max(0, len(progress) - progress_every)]["energy_per_site"]
            ),
        }
        seed_results.append(result)
        partial["seed_results"] = seed_results
        partial.pop("active_seed", None)
        atomic_json(partial, partial_path)
        print("SEED_RESULT " + json.dumps(result, sort_keys=True, allow_nan=False), flush=True)

    energies = np.asarray([result["energy_per_site"] for result in seed_results])
    sigmas = np.asarray([result["sigma_per_site"] for result in seed_results])
    seed_sem = (
        float(np.std(energies, ddof=1) / np.sqrt(len(energies)))
        if len(energies) > 1
        else 0.0
    )
    combined_sigma = float(np.sqrt(seed_sem**2 + np.sum(sigmas**2) / len(sigmas) ** 2))
    r_hats = [result["r_hat"] for result in seed_results if result["r_hat"] is not None]
    aggregate = {
        "energy_per_site": float(np.mean(energies)),
        "sigma_per_site": combined_sigma,
        "seed_sem_per_site": seed_sem,
        "seed_spread_per_site": float(np.max(energies) - np.min(energies)),
        "variance_per_site": float(np.mean([result["variance_per_site"] for result in seed_results])),
        "max_tail_drift_per_site": float(np.max([result["tail_drift_per_site"] for result in seed_results])),
        "max_r_hat": float(np.max(r_hats)) if r_hats else None,
    }
    convergence = {
        "variance_decreased_all_seeds": all(
            result["variance_per_site"] < result["initial_variance_per_site"]
            for result in seed_results
        ),
        "seed_spread_below_0p02": aggregate["seed_spread_per_site"] < 0.02,
        "tail_drift_below_0p01": aggregate["max_tail_drift_per_site"] < 0.01,
        "r_hat_below_1p1": aggregate["max_r_hat"] is not None and aggregate["max_r_hat"] < 1.1,
    }
    convergence["passed"] = all(convergence.values())
    manifest = {
        "status": "success",
        "cell_id": cell["cell_id"],
        "params": params,
        "settings": settings,
        "provenance": spec.get("provenance", {}),
        "backend": {
            "python": platform.python_version(),
            "netket": nk.__version__,
            "jax": jax.__version__,
            "x64": bool(jax.config.jax_enable_x64),
            "devices": [str(device) for device in jax.devices()],
        },
        "seed_results": seed_results,
        "aggregate": aggregate,
        "convergence": convergence,
        "wall_s": time.time() - started,
    }
    atomic_json(manifest, manifest_path)
    print("FINAL " + json.dumps(manifest, sort_keys=True, allow_nan=False), flush=True)
except Exception as error:
    failure = {
        **partial,
        "status": "failed",
        "error": repr(error),
        "traceback": traceback.format_exc(),
        "wall_s": time.time() - started,
    }
    atomic_json(failure, manifest_path)
    print("FAILED " + json.dumps({"error": repr(error)}, sort_keys=True), flush=True)
    raise
