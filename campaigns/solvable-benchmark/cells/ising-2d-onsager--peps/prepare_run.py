#!/usr/bin/env python3
import argparse
import json
import pathlib
import subprocess


CELL = "ising-2d-onsager--peps"
BASE_COMMIT = "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"
THERMO_DELTA_T = 1.0e-3
TEMPERATURES = [
    1.5,
    2.0 - THERMO_DELTA_T,
    2.0 + THERMO_DELTA_T,
    2.0,
    2.2,
    2.25,
    2.269185314213022,
    2.28,
    2.3,
    3.0,
    8.0,
]

parser = argparse.ArgumentParser()
parser.add_argument("chi_env", type=int)
parser.add_argument("--label", default="redo")
args = parser.parse_args()

repo = pathlib.Path(__file__).resolve().parents[4]
run_id = f"{CELL}-{args.label}-chi{args.chi_env}"
run_dir = repo / "results" / run_id
run_dir.mkdir(parents=True, exist_ok=True)

oracle = []
for temperature in TEMPERATURES:
    output = subprocess.check_output(
        [
            "uv",
            "run",
            "--project",
            str(repo / ".knowledge" / "solvable"),
            "python",
            str(repo / ".knowledge" / "solvable" / "ising-2d-onsager" / "oracle.py"),
            "--T",
            repr(temperature),
            "--L",
            "2",
            "--json",
        ],
        text=True,
    )
    oracle.append({"T": temperature, **json.loads(output)})

axes_path = run_dir / "axes.json"
settings_path = run_dir / "settings.json"
provenance_path = run_dir / "provenance.json"
axes_path.write_text(json.dumps({"chi_env": [args.chi_env]}, indent=2) + "\n")
settings_path.write_text(
    json.dumps(
        {
            "J": 1.0,
            "lattice": "infinite square lattice, 1x1 unit cell",
            "boundary": "thermodynamic limit",
            "tensor_bond_dimension": 2,
            "fixed_tensor": True,
            "tol": 1.0e-8,
            "maxiter": 500,
            "remedy_maxiter": 2000,
            "thermo_delta_T": THERMO_DELTA_T,
            "temperatures": TEMPERATURES,
            "oracle": oracle,
            "symmetry_breaking": "fixed random initialization at the first temperature, then warm-start each temperature from the preceding CTMRG environment; report abs(m); no explicit field; residual-capped points retained when f, m, and u are observable-converged",
        },
        indent=2,
    )
    + "\n"
)
provenance_path.write_text(
    json.dumps(
        {
            "base_commit": BASE_COMMIT,
            "method_card": "skills/method-peps/SKILL.md",
            "tool_card": "skills/using-pepskit/SKILL.md",
            "oracle_source": ".knowledge/solvable/ising-2d-onsager/oracle.py",
            "claims": ["fixed-tensor CTMRG chi_env convergence against Onsager/Yang thermodynamic oracle"],
        },
        indent=2,
    )
    + "\n"
)

subprocess.run(
    [
        "uv",
        "run",
        "--with",
        "matplotlib",
        "python",
        str(repo / "scripts" / "parameter_scan.py"),
        "plan",
        "--axes",
        str(axes_path),
        "--run-id",
        run_id,
        "--settings",
        str(settings_path),
        "--provenance",
        str(provenance_path),
    ],
    cwd=repo,
    check=True,
)
print(run_id, flush=True)
