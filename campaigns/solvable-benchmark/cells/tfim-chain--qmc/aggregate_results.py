#!/usr/bin/env python3
import glob
import json
import math
import os
import statistics
from datetime import datetime, timezone

replica_files = sorted(glob.glob(os.path.join(os.environ["TFIM_REPLICA_ROOT"], "replica_*.json")))
replicas = [json.load(open(path)) for path in replica_files]
grouped = {}
for replica in replicas:
    for observation in replica["observations"]:
        grouped.setdefault(observation["beta"], []).append(observation)

observations = []
for beta in sorted(grouped):
    group = grouped[beta]
    energies = [observation["energy_per_site"] for observation in group]
    within_sigmas = [observation["energy_sigma"] for observation in group]
    signs = [observation["average_sign"] for observation in group]
    count = len(group)
    between_sigma = statistics.stdev(energies) / math.sqrt(count) if count > 1 else within_sigmas[0]
    within_sigma = math.sqrt(sum(sigma * sigma for sigma in within_sigmas)) / count
    combined = dict(group[0])
    combined.update(
        energy_per_site=statistics.mean(energies),
        energy_sigma=max(between_sigma, within_sigma),
        average_sign=statistics.mean(signs),
        sign_sigma=statistics.stdev(signs) / math.sqrt(count) if count > 1 else group[0]["sign_sigma"],
        replica_count=count,
        replica_energies=energies,
        between_replica_sigma=between_sigma,
        within_replica_sigma=within_sigma,
    )
    observations.append(combined)
    print(
        "PROGRESS aggregate beta={} E={} sigma={} sign={}".format(
            beta,
            combined["energy_per_site"],
            combined["energy_sigma"],
            combined["average_sign"],
        ),
        flush=True,
    )

first = replicas[0]
manifest = {
    "status": "ok",
    "cell": "tfim-chain--qmc",
    "job_id": first["job_id"],
    "partition": first["partition"],
    "cpus": first["cpus"],
    "node": first["node"],
    "started": first["started"],
    "updated": datetime.now(timezone.utc).isoformat(),
    "sweeps_target": int(os.environ["TFIM_FINAL_SWEEPS"]),
    "thermalization": int(os.environ["TFIM_THERMALIZATION"]),
    "binsize": int(os.environ["TFIM_BINSIZE"]),
    "replica_count": len(replicas),
    "beta_factors": [float(value) for value in os.environ["TFIM_BETA_FACTORS"].split(",")],
    "observations": observations,
}
with open(os.environ["TFIM_MANIFEST_JSON"], "w") as output:
    json.dump(manifest, output, indent=2)
    output.write("\n")
