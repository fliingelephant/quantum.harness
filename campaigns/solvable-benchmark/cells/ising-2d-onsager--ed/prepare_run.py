#!/usr/bin/env python3
import argparse
import importlib.util
import json
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument("L", type=int)
parser.add_argument("--temperature", type=float, default=2.0)
args = parser.parse_args()

repo = Path(__file__).resolve().parents[4]
oracle_path = repo / ".knowledge/solvable/ising-2d-onsager/oracle.py"
spec = importlib.util.spec_from_file_location("ising_2d_onsager_oracle", oracle_path)
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
exact = oracle.compute(T=args.temperature, L=args.L)
run = f"ising-2d-onsager--ed-L{args.L}"
run_dir = repo / "results" / run
run_dir.mkdir(parents=True, exist_ok=True)
payload = {
    "run": run,
    "cells": [{
        "cell_id": f"L{args.L}",
        "params": {
            "L": args.L,
            "T": args.temperature,
            "oracle_logZ": exact["logZ_finite"],
            "oracle_internal_energy": exact["internal_energy"],
            "oracle_source": ".knowledge/solvable/ising-2d-onsager/oracle.py",
        },
    }],
}
(run_dir / "run_spec.json").write_text(json.dumps(payload, indent=2) + "\n")
print(run_dir / "run_spec.json")

