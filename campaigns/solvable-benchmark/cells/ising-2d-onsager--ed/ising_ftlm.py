#!/usr/bin/env python3
import argparse
import csv
import json
import math
import os
import time

import numpy as np
import quspin
from quspin.basis import spin_basis_general
from quspin.operators import hamiltonian
from quspin.tools.evolution import expm_multiply_parallel
from quspin.tools.lanczos import FTLM_static_iteration, lanczos_full


def bootstrap_observables(z_samples, e_samples, n_sites, rng, count=500):
    z_samples = np.asarray(z_samples, dtype=np.float64)
    e_samples = np.asarray(e_samples, dtype=np.float64)
    logz = math.log(float(np.mean(z_samples)))
    energy = float(np.mean(e_samples) / np.mean(z_samples) / n_sites)
    indices = rng.integers(0, len(z_samples), size=(count, len(z_samples)))
    z_boot = np.mean(z_samples[indices], axis=1)
    e_boot = np.mean(e_samples[indices], axis=1)
    logz_boot = np.log(z_boot)
    energy_boot = e_boot / z_boot / n_sites
    return logz, energy, float(np.std(logz_boot, ddof=1)), float(np.std(energy_boot, ddof=1))


parser = argparse.ArgumentParser()
parser.add_argument("--run-spec", required=True)
parser.add_argument("--task-index", type=int, default=1)
parser.add_argument("--output-dir", required=True)
args = parser.parse_args()

cell = json.load(open(args.run_spec))["cells"][args.task_index - 1]
params = cell["params"]
L = int(params["L"])
N = L * L
temperature = float(params["T"])
beta = 1.0 / temperature
random_vectors = int(params["random_vectors"])
lanczos_depth = int(params["lanczos_depth"])
seed = int(params["seed"])
estimator = params.get("estimator", "ftlm")
rng = np.random.default_rng(seed)
bootstrap_rng = np.random.default_rng(seed + 1000000)
started = time.perf_counter()

# Each undirected torus bond is represented once: +x and +y from every site.
bonds = []
for y in range(L):
    for x in range(L):
        site = x + L * y
        bonds.append([-4.0, site, ((x + 1) % L) + L * y])
        bonds.append([-4.0, site, x + L * ((y + 1) % L)])
static = [["zz", bonds]]

sector_data = []
dimension_sum = 0
max_block_dim = 0
max_krylov_bytes = 0
max_hermiticity_error = 0.0
diagnostic_exact_z = 0.0
diagnostic_exact_e = 0.0
for nup in range(N + 1):
    expected = math.comb(N, nup)
    basis = spin_basis_general(N, Nup=nup, pauli=False)
    actual = int(basis.Ns)
    print(
        f"PROGRESS stage=dimension nup={nup} actual={actual} expected={expected}",
        flush=True,
    )
    if actual != expected:
        raise RuntimeError(f"basis mismatch in nup={nup}: {actual} != {expected}")
    H = hamiltonian(
        static,
        [],
        basis=basis,
        dtype=np.float64,
        check_herm=True,
        check_symm=True,
        check_pcon=True,
    )
    antihermitian = H.static - H.static.getH()
    hermiticity_error = float(np.max(np.abs(antihermitian.data))) if antihermitian.nnz else 0.0
    print(
        f"PROGRESS stage=hermiticity nup={nup} error={hermiticity_error:.17g}",
        flush=True,
    )
    krylov_dim = min(lanczos_depth, max(1, actual - 1))
    stored_vectors = krylov_dim if estimator == "ftlm" else 3
    krylov_bytes = stored_vectors * actual * np.dtype(np.float64).itemsize
    print(
        f"PROGRESS stage=memory nup={nup} krylov_dim={krylov_dim} "
        f"krylov_basis_bytes={krylov_bytes}",
        flush=True,
    )
    dimension_sum += actual
    max_block_dim = max(max_block_dim, actual)
    max_krylov_bytes = max(max_krylov_bytes, krylov_bytes)
    max_hermiticity_error = max(max_hermiticity_error, hermiticity_error)
    if L <= 4:
        diagonal = H.static.diagonal()
        weights = np.exp(-beta * diagonal)
        diagnostic_exact_z += float(np.sum(weights))
        diagnostic_exact_e += float(np.dot(diagonal, weights))
    exponential = (
        expm_multiply_parallel(H.static, a=-0.5 * beta, dtype=np.float64)
        if estimator == "tpq"
        else None
    )
    sector_data.append((nup, actual, krylov_dim, H, exponential))

full_dim = 1 << N
if dimension_sum != full_dim:
    raise RuntimeError(f"sector dimension sum mismatch: {dimension_sum} != {full_dim}")
if L <= 4:
    print(
        f"PROGRESS stage=exact-diagonal-diagnostic logZ={math.log(diagnostic_exact_z):.15g} "
        f"internal_energy_per_site={diagnostic_exact_e / diagnostic_exact_z / N:.15g}",
        flush=True,
    )

z_samples = np.zeros(random_vectors, dtype=np.float64)
e_samples = np.zeros(random_vectors, dtype=np.float64)
effective_depth_min = lanczos_depth
effective_depth_max = 0
sample_wall = []
for sample in range(random_vectors):
    sample_started = time.perf_counter()
    z_total = 0.0
    e_total = 0.0
    for nup, dim, krylov_dim, H, exponential in sector_data:
        if dim == 1:
            energy = float(H.static.diagonal()[0])
            identity_estimate = math.exp(-beta * energy)
            energy_estimate = energy * identity_estimate
            effective_depth = 1
        elif estimator == "tpq":
            vector = rng.standard_normal(dim)
            vector /= np.linalg.norm(vector)
            thermal_vector = exponential.dot(vector)
            identity_estimate = float(np.vdot(thermal_vector, thermal_vector).real)
            energy_estimate = float(
                np.vdot(thermal_vector, H.dot(thermal_vector)).real
            )
            effective_depth = 0
        else:
            vector = rng.standard_normal(dim)
            vector /= np.linalg.norm(vector)
            h_vector = H.dot(vector)
            alpha = float(np.vdot(vector, h_vector).real)
            first_residual = float(np.linalg.norm(h_vector - alpha * vector))
            if first_residual < 1.0e-13 * max(1.0, abs(alpha)):
                identity_estimate = math.exp(-beta * alpha)
                energy_estimate = alpha * identity_estimate
                effective_depth = 1
            else:
                eigenvalues, eigenvectors, lanczos_vectors = lanczos_full(
                    H,
                    vector,
                    krylov_dim,
                    full_ortho=False,
                    eps=1.0e-13,
                )
                observables, identity_estimate = FTLM_static_iteration(
                    {"energy": H},
                    eigenvalues,
                    eigenvectors,
                    lanczos_vectors,
                    beta=beta,
                )
                identity_estimate = float(np.real(identity_estimate))
                energy_estimate = float(np.real(observables["energy"]))
                effective_depth = len(eigenvalues)
        effective_depth_min = min(effective_depth_min, effective_depth)
        effective_depth_max = max(effective_depth_max, effective_depth)
        z_total += dim * identity_estimate
        e_total += dim * energy_estimate
    z_samples[sample] = z_total
    e_samples[sample] = e_total
    elapsed = time.perf_counter() - sample_started
    sample_wall.append(elapsed)
    running_logz, running_energy, _, _ = bootstrap_observables(
        z_samples[: sample + 1],
        e_samples[: sample + 1],
        N,
        bootstrap_rng,
        count=100,
    )
    print(
        f"PROGRESS stage=sample sample={sample + 1}/{random_vectors} "
        f"wall_s={elapsed:.6f} running_logZ={running_logz:.15g} "
        f"running_internal_energy_per_site={running_energy:.15g}",
        flush=True,
    )

logz, internal_energy, logz_sigma, internal_energy_sigma = bootstrap_observables(
    z_samples,
    e_samples,
    N,
    bootstrap_rng,
)
oracle_logz = float(params["oracle_logZ"])
reference_internal_energy = float(params["reference_internal_energy"])
observation = {
    "L": L,
    "N": N,
    "T": temperature,
    "full_dim": full_dim,
    "sector_count": N + 1,
    "max_block_dim": max_block_dim,
    "random_vectors": random_vectors,
    "lanczos_depth_requested": lanczos_depth,
    "lanczos_depth_effective_min": effective_depth_min,
    "lanczos_depth_effective_max": effective_depth_max,
    "max_krylov_basis_bytes": max_krylov_bytes,
    "hermiticity_error": max_hermiticity_error,
    "logZ": logz,
    "oracle_logZ": oracle_logz,
    "logZ_rel_err": abs(logz - oracle_logz) / abs(oracle_logz),
    "logZ_sigma": logz_sigma,
    "internal_energy_per_site": internal_energy,
    "reference_internal_energy": reference_internal_energy,
    "reference_internal_energy_kind": params["reference_internal_energy_kind"],
    "internal_energy_rel_err": abs(internal_energy - reference_internal_energy)
    / abs(reference_internal_energy),
    "internal_energy_sigma": internal_energy_sigma,
    "mean_sample_wall_s": float(np.mean(sample_wall)),
    "total_wall_s": time.perf_counter() - started,
    "threads": int(os.environ.get("OMP_NUM_THREADS", "1")),
    "seed": seed,
    "estimator": estimator,
}
os.makedirs(args.output_dir, exist_ok=True)
with open(os.path.join(args.output_dir, "observables.tsv"), "w", newline="") as handle:
    writer = csv.DictWriter(handle, delimiter="\t", fieldnames=observation.keys())
    writer.writeheader()
    writer.writerow(observation)
manifest = {
    "status": "ok",
    "cell": "ising-2d-onsager--ed",
    "size": L,
    "hamiltonian": "-J sum_<ij> s_i s_j with s_i=2*S_i^z",
    "J": 1.0,
    "temperature": temperature,
    "boundary": "square torus PBC",
    "sectors": "all nup=0..N sampled separately and summed; spatial symmetries deliberately unresolved",
    "route": f"{estimator.upper()} stochastic trace in every fixed-nup sector",
    "software": f"QuSpin {quspin.__version__}",
    "base_commit": "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea",
    "observation": observation,
    "oracle_source": params["oracle_source"],
}
with open(os.path.join(args.output_dir, "manifest.json"), "w") as handle:
    json.dump(manifest, handle, indent=2, sort_keys=True)
    handle.write("\n")
print(
    f"PROGRESS stage=complete logZ={logz:.15g} logZ_sigma={logz_sigma:.6g} "
    f"internal_energy_per_site={internal_energy:.15g} "
    f"internal_energy_sigma={internal_energy_sigma:.6g}",
    flush=True,
)
