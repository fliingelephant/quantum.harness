#!/usr/bin/env python3
import csv
import json
import math
from pathlib import Path


cell_dir = Path(__file__).resolve().parent
repo = cell_dir.parents[3]
result = json.loads((cell_dir / "result.json").read_text())
choices = json.loads((cell_dir / "choices.json").read_text())
bootstrap = json.loads((repo / "campaigns/solvable-benchmark/bootstrap.json").read_text())

assert result["cell"] == "tfim-chain--mps"
assert result["base_commit"] == bootstrap["base_commit"]
assert result["worker_model"] == bootstrap["worker_model"] == "gpt-5.6-sol"
assert result["status_runtime"] == "COMPLETED"
assert result["failure"] is None and result["unsuitable"] is None
assert all(key not in result for key in ("verdict", "max_size_ok", "accuracy_at_max", "budget_exceeded"))

with (cell_dir / "raw/sacct.tsv").open(newline="") as stream:
    sacct = {
        int(row["JobIDRaw"]): row
        for row in csv.DictReader(stream, delimiter="|")
        if row["JobIDRaw"]
    }

assert len(result["runs"]) == 10
assert {run["slurm_job"] for run in result["runs"]} == set(sacct)
for run in result["runs"]:
    row = sacct[run["slurm_job"]]
    assert run["attempt_status"] == row["State"]
    assert run["partition"] == row["Partition"]
    assert run["wall_s"] == int(row["ElapsedRaw"])
    assert math.isclose(run["core_h_sacct"], int(row["CPUTimeRAW"]) / 3600, rel_tol=0, abs_tol=1e-14)
    assert run["core_h_request"] <= 100
    assert set(run["timeline"]) == {"submitted", "started", "ended"}
    assert "pending_reason" in run
    assert run["monitor_events"]
    assert all(event["event"] in {"PD->R", "tail-progress", "stall", "cancel-retry"} for event in run["monitor_events"])
    if run["obs"]:
        obs = run["obs"][0]
        assert obs["name"] == "e0_per_site" and obs["sigma"] is None
        assert math.isclose(obs["oracle"], -4 / math.pi, rel_tol=0, abs_tol=2e-16)
        assert math.isclose(obs["rel_err"], abs((obs["value"] - obs["oracle"]) / obs["oracle"]), rel_tol=2e-15)

successful = [run for run in result["runs"] if run["attempt_status"] == "COMPLETED" and run["obs"]]
assert [run["size"] for run in successful] == [4, 8, 16, 32, 64, 128, 256]
assert all(run["diagnostics"]["converged"] for run in successful)
assert all(run["diagnostics"]["bnorm"] <= 1e-10 for run in successful)
errors = [run["obs"][0]["rel_err"] for run in successful]
assert all(later < earlier for earlier, later in zip(errors, errors[1:]))

core_hours = sum(int(row["CPUTimeRAW"]) for row in sacct.values()) / 3600
assert math.isclose(result["core_hours_total"], core_hours, rel_tol=0, abs_tol=1e-14)
assert math.isclose(result["largest_single_run_core_h"], max(int(row["CPUTimeRAW"]) for row in sacct.values()) / 3600, rel_tol=0, abs_tol=1e-14)
assert result["fuse_tripped"] is False and result["core_hours_total"] < 200
assert result["ladder_termination"]["next_size"] == 512
assert result["ladder_termination"]["projected_core_h"] > 100

for entry in choices:
    card, line = entry["card_ref"].rsplit(":", 1)
    target = repo / card
    assert target.is_file(), entry["card_ref"]
    assert 1 <= int(line) <= len(target.read_text().splitlines()), entry["card_ref"]

assert len({entry["decision"] for entry in choices}) == len(choices)
assert json.loads((cell_dir / "raw/cleanup.json").read_text())["removed"] is True
manifest = (cell_dir / "Manifest.toml").read_text()
assert '[[deps.MPSKit]]' in manifest and 'version = "0.13.13"' in manifest
assert '[[deps.MPSKitModels]]' in manifest and 'version = "0.4.7"' in manifest
assert '[[deps.TensorKit]]' in manifest and 'version = "0.17.1"' in manifest

for artifact in result["artifacts"]:
    assert (cell_dir / artifact).exists(), artifact

global_deviations = [
    json.loads(line)
    for line in (repo / "campaigns/solvable-benchmark/deviations.jsonl").read_text().splitlines()
    if line.strip()
]
own_global = [entry for entry in global_deviations if entry.get("cell") == "tfim-chain--mps"]
assert {(entry["rule"], entry["what"]) for entry in own_global} == {
    (entry["rule"], entry["what"]) for entry in result["deviations"]
}
for entry in result["deviations"]:
    evidence_path, evidence_line = entry["evidence"].rsplit(":", 1)
    evidence = repo / evidence_path if evidence_path.startswith("scripts/") else cell_dir / evidence_path
    assert evidence.is_file(), entry["evidence"]
    assert 1 <= int(evidence_line) <= len(evidence.read_text(errors="replace").splitlines()), entry["evidence"]

print(
    "AUDIT PASS: "
    f"{len(successful)} completed rungs; max D={successful[-1]['size']}; "
    f"rel_err={errors[-1]:.16g}; core_hours={core_hours:.15g}; "
    f"next_projection={result['ladder_termination']['projected_core_h']:.15g}"
)
