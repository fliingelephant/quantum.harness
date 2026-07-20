#!/usr/bin/env python3
"""Audit binding QCS cell records against fetched scheduler evidence."""

import json
import math
from pathlib import Path


cell_dir = Path(__file__).resolve().parent
repo = cell_dir.parents[3]


def assert_finite(value):
    if isinstance(value, float):
        assert math.isfinite(value), value
    elif isinstance(value, list):
        for item in value:
            assert_finite(item)
    elif isinstance(value, dict):
        for item in value.values():
            assert_finite(item)


result = json.loads((cell_dir / "result.json").read_text())
choices = json.loads((cell_dir / "choices.json").read_text())
deviations = json.loads((cell_dir / "deviations-cell.json").read_text())
bootstrap = json.loads((repo / "campaigns/solvable-benchmark/bootstrap.json").read_text())

assert result["cell"] == "ising-2d-onsager--qcs"
assert result["base_commit"] == bootstrap["base_commit"]
assert result["worker_model"] == bootstrap["worker_model"] == "gpt-5.6-sol"
assert result["status_runtime"] == "FAILED"
assert result["failure"]["evidence"] == "run.log:120"
assert result["unsuitable"] is None
assert result["deviations"] == deviations
assert result["remote_cleanup"]["removed"] is True
assert result["remote_cleanup"]["verification"] == "CLEANUP_OK"
assert result["hard_wall"]["projected_core_h"] > result["hard_wall"]["cap_core_h"]
assert_finite(result)

total = 0.0
for run in result["runs"]:
    fields = (cell_dir / f"sacct-{run['slurm_job']}.txt").read_text().strip().split("|")
    assert run["state"] == fields[1]
    assert run["wall_s"] == int(fields[4])
    expected = int(fields[5]) / 3600.0
    assert math.isclose(run["core_h_sacct"], expected, rel_tol=0, abs_tol=1e-15)
    assert run["timeline"] == {
        "submitted": fields[6],
        "started": fields[7],
        "ended": fields[8],
    }
    assert run["core_h_request"] <= 100.0
    assert run["pending_reason"] is None
    event_names = {event["event"] for event in run["monitor_events"]}
    assert {"PD->R", "tail-progress", "sacct"} <= event_names
    assert len(run["obs"]) == 1
    assert run["obs"][0]["sigma"] is None
    total += expected

assert math.isclose(result["core_hours_total"], total, rel_tol=0, abs_tol=1e-15)
assert math.isclose(
    result["largest_single_run_core_h"],
    max(run["core_h_sacct"] for run in result["runs"]),
    rel_tol=0,
    abs_tol=1e-15,
)
assert result["core_hours_total"] < 200.0 and not result["fuse_tripped"]

for choice in choices:
    path_text, line_text = choice["card_ref"].rsplit(":", 1)
    lines = (repo / path_text).read_text().splitlines()
    line_number = int(line_text)
    assert 1 <= line_number <= len(lines)
    assert lines[line_number - 1].strip()

global_deviations = [
    json.loads(line)
    for line in (repo / "campaigns/solvable-benchmark/deviations.jsonl").read_text().splitlines()
]
assert deviations == [entry for entry in global_deviations if entry.get("cell") == result["cell"]]

for artifact in result["artifacts"]:
    assert (cell_dir / artifact).is_file(), artifact

print(
    f"AUDIT_OK runs={len(result['runs'])} core_hours_total={total:.12f} "
    f"largest_single={result['largest_single_run_core_h']:.12f} "
    f"choices={len(choices)} deviations={len(deviations)} artifacts={len(result['artifacts'])}"
)
