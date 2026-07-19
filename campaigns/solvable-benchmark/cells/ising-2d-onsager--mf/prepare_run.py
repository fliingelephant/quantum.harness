#!/usr/bin/env python3
import json
import pathlib
import sys


size = int(sys.argv[1])
run = f"ising-2d-onsager--mf-L{size}"
root = pathlib.Path(__file__).resolve().parents[4]
path = root / "results" / run / "run_spec.json"
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(
    json.dumps(
        {
            "run_id": run,
            "cells": [{"cell_id": f"L{size}", "params": {"L": size}}],
        },
        indent=2,
    )
    + "\n"
)
print(path)
