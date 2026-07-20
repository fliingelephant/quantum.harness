#!/usr/bin/env python3
import json
import math
import pathlib


CELL = pathlib.Path(__file__).resolve().parent
REPO = CELL.parents[3]


def load(name):
    return json.loads((CELL / name).read_text(), parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def check_finite(value):
    if isinstance(value, float):
        assert math.isfinite(value)
    elif isinstance(value, dict):
        for item in value.values():
            check_finite(item)
    elif isinstance(value, list):
        for item in value:
            check_finite(item)


required = {
    "brief.md",
    "choices.json",
    "result.json",
    "worker-report.md",
    "run.log",
    "peps_ising.jl",
    "diagnose_energy.jl",
    "run_peps.sh",
    "run_diagnosis.sh",
    "submit_rung.sh",
    "ladder.png",
    "ladder.pdf",
    "Project.toml",
    "Manifest.toml",
}
for name in required:
    path = CELL / name
    assert path.is_file() and path.stat().st_size > 0, name

result = load("result.json")
choices = load("choices.json")
deviations = load("deviations-cell.json")
diagnosis = load("energy-diagnosis.json")
check_finite(result)
check_finite(choices)
check_finite(deviations)

assert result["cell"] == "ising-2d-onsager--peps"
assert result["base_commit"] == "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"
assert result["worker_model"] == "gpt-5.6-sol"
assert result["status_runtime"] == "COMPLETED"
assert result["deviations"] == deviations
assert not result["fuse_tripped"]

runs = result["runs"]
assert len(runs) == 13
assert len({run["slurm_job"] for run in runs}) == len(runs)
for run in runs:
    assert run["core_h_request"] <= 100
    assert run["core_h_sacct"] >= 0
    assert run["wall_s"] >= 0
    assert set(run["timeline"]) == {"submitted", "started", "ended"}
    assert "pending_reason" in run
    assert run["monitor_events"]
    for event in run["monitor_events"]:
        assert {"t", "event", "note"} <= event.keys()
    for obs in run["obs"]:
        assert {"name", "value", "oracle", "rel_err", "sigma"} <= obs.keys()

total = sum(run["core_h_sacct"] for run in runs)
assert math.isclose(result["core_hours_total"], total, rel_tol=0, abs_tol=1e-12)
assert math.isclose(result["largest_single_run_core_h"], max(run["core_h_sacct"] for run in runs), rel_tol=0, abs_tol=1e-12)

productive = {run["size"]: run for run in runs if run.get("attempt") in {"redo", "redo-warmstart"}}
assert set(productive) == {20, 40, 80, 160}
last = productive[160]
termination = result["ladder_termination"]
assert termination["last_size"] == 160 and termination["next_size"] == 320
assert math.isclose(termination["projected_next_core_h"], last["core_h_sacct"] * 8, rel_tol=0, abs_tol=1e-12)
assert termination["projected_next_core_h"] > termination["per_run_core_h_cap"] == 100

sacct = {}
for line in (CELL / "sacct.txt").read_text().splitlines():
    if line.strip():
        fields = line.split("|")
        sacct[int(fields[0])] = int(fields[3])
assert set(sacct) == {run["slurm_job"] for run in runs}
for run in runs:
    assert math.isclose(run["core_h_sacct"], sacct[run["slurm_job"]] / 3600, rel_tol=0, abs_tol=1e-12)

for entry in choices:
    reference, line = entry["card_ref"].rsplit(":", 1)
    path = REPO / reference
    assert path.is_file() and 1 <= int(line) <= len(path.read_text().splitlines()), entry
for entry in deviations:
    reference, line = entry["evidence"].rsplit(":", 1)
    path = REPO / reference
    assert path.is_file() and 1 <= int(line) <= len(path.read_text().splitlines()), entry

for artifact in result["artifacts"]:
    assert (CELL / artifact).is_file(), artifact
assert required <= set(result["artifacts"])

assert max(item["documented_abs_err"] for item in diagnosis["results"]) > 0.1
assert max(item["validated_abs_err"] for item in diagnosis["results"]) < 1e-10
manifest = load("manifest-redo-chi160.json")
at_t2 = next(item for item in manifest["observations"] if item["T"] == 2.0)
assert at_t2["internal_energy_rel_err"] < 3e-15
assert at_t2["thermo_internal_energy_rel_err"] < 2e-7
assert at_t2["free_energy_rel_err"] < 1e-15
assert at_t2["magnetization_rel_err"] < 1e-15
assert max(item["tiny_energy_abs_err"] for item in manifest["observations"]) < 1e-13

def keys(value):
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from keys(item)
    elif isinstance(value, list):
        for item in value:
            yield from keys(item)


assert not ({"OK", "BUDGET_EXCEEDED", "max_size_ok", "accuracy_at_max"} & set(keys(result)))
assert "event=cleanup-complete" in (CELL / "run.log").read_text()
print(
    f"PASS required={len(required)} runs={len(runs)} choices={len(choices)} "
    f"deviations={len(deviations)} core_h={total:.12g} projected_chi320={termination['projected_next_core_h']:.12g}"
)
