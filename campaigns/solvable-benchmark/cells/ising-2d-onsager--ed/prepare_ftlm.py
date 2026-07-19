#!/usr/bin/env python3
import argparse
import importlib.util
import json
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument("L", type=int)
parser.add_argument("--temperature", type=float, default=2.0)
parser.add_argument("--random-vectors", type=int, default=20)
parser.add_argument("--lanczos-depth", type=int, default=50)
parser.add_argument("--estimator", choices=("ftlm", "tpq"), default="ftlm")
args = parser.parse_args()

repo = Path(__file__).resolve().parents[4]
oracle_path = repo / ".knowledge/solvable/ising-2d-onsager/oracle.py"
spec = importlib.util.spec_from_file_location("ising_2d_onsager_oracle", oracle_path)
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
exact = oracle.compute(T=args.temperature, L=args.L)

reference_internal_energy = exact["internal_energy"]
reference_kind = "Onsager thermodynamic limit"
if args.L == 4:
    dense = json.loads(
        (repo / "campaigns/solvable-benchmark/cells/ising-2d-onsager--ed/manifest-L4.json").read_text()
    )
    reference_internal_energy = dense["observation"]["internal_energy_per_site"]
    reference_kind = "accepted dense finite-torus ED"

run = f"ising-2d-onsager--ed-{args.estimator}-L{args.L}"
run_dir = repo / "results" / run
run_dir.mkdir(parents=True, exist_ok=True)
payload = {
    "run": run,
    "cells": [{
        "cell_id": f"{args.estimator}-L{args.L}",
        "params": {
            "L": args.L,
            "T": args.temperature,
            "random_vectors": args.random_vectors,
            "lanczos_depth": args.lanczos_depth,
            "estimator": args.estimator,
            "seed": 20260720 + args.L,
            "oracle_logZ": exact["logZ_finite"],
            "reference_internal_energy": reference_internal_energy,
            "reference_internal_energy_kind": reference_kind,
            "oracle_source": ".knowledge/solvable/ising-2d-onsager/oracle.py",
        },
    }],
}
(run_dir / "run_spec.json").write_text(json.dumps(payload, indent=2) + "\n")
print(run_dir / "run_spec.json", flush=True)
