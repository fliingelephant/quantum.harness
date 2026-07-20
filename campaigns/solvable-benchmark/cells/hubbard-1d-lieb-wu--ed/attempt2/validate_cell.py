#!/usr/bin/env python3
import json
import math
import re
from pathlib import Path


cell_dir = Path(__file__).resolve().parent
repo = cell_dir.parents[3]
result = json.loads((cell_dir / "result.json").read_text())
choices = json.loads((cell_dir / "choices.json").read_text())
projection = json.loads((cell_dir / "projection.json").read_text())
cleanup = json.loads((cell_dir / "cleanup-evidence.json").read_text())

assert result["cell"] == "hubbard-1d-lieb-wu--ed"
assert result["base_commit"] == "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"
assert result["worker_model"] == "gpt-5.6-sol"
assert result["status_runtime"] == "COMPLETED"
assert result["failure"] is None and result["unsuitable"] is None
assert len(result["runs"]) == 7
assert [run["slurm_job"] for run in result["runs"]] == [
    10007933, 10007938, 10007941, 10007943, 10007946, 10007952, 10007982
]
assert [run["state"] for run in result["runs"]] == ["FAILED"] + ["COMPLETED"] * 6

for run in result["runs"]:
    assert run["core_h_request"] <= 100.0
    assert isinstance(run["core_h_sacct"], (int, float))
    assert run["wall_s"] >= 0
    assert set(run["timeline"]) == {"submitted", "started", "ended"}
    assert run["pending_reason"] is None
    events = run["monitor_events"]
    assert any(event["event"] == "submitted" for event in events)
    assert any(event["event"] == "PD->R" for event in events)
    assert any(event["event"] == "tail-progress" for event in events)
    assert any(
        event["event"] == "left-queue"
        or (event["event"] == "queue" and event.get("state", "").startswith("not-in-queue"))
        for event in events
    )
    if run["state"] == "COMPLETED":
        assert run["obs"] and run["obs"][0]["name"] == "e0_per_site"
        assert run["obs"][0]["sigma"] is None
        assert math.isfinite(run["obs"][0]["value"])

raw_cpu_seconds = []
for line in (repo / "results/hubbard-1d-lieb-wu--ed-accounting/sacct-raw.psv").read_text().splitlines():
    raw_cpu_seconds.append(int(line.split("|")[5]))
assert math.isclose(sum(raw_cpu_seconds) / 3600, result["core_hours_total"], abs_tol=1e-12)
assert math.isclose(max(raw_cpu_seconds) / 3600, result["largest_single_run_core_h"], abs_tol=1e-12)
assert result["core_hours_total"] == 81.01
assert not result["fuse_tripped"]

l6_crosscheck = result["runs"][1]["obs"][1]
assert l6_crosscheck["rel_err"] < 1e-12
assert result["runs"][-1]["size"] == 18
assert result["runs"][-1]["obs"][0]["value"] == -0.5759016662968233
assert projection["to_size"] == 20
assert projection["to_block_dim"] == math.comb(20, 10) ** 2
assert projection["projected_core_h"] > projection["single_run_cap_core_h"]
assert cleanup["removed"] is True

for entry in choices:
    path_text, line_text = entry["card_ref"].rsplit(":", 1)
    path = repo / path_text
    assert path.is_file(), entry["card_ref"]
    line = int(line_text)
    assert 1 <= line <= len(path.read_text().splitlines()), entry["card_ref"]

for artifact in result["artifacts"]:
    assert (cell_dir / artifact).is_file(), artifact

global_deviations = [
    json.loads(line)
    for line in (repo / "campaigns/solvable-benchmark/deviations.jsonl").read_text().splitlines()
]
for deviation in result["deviations"]:
    assert deviation in global_deviations, deviation
    evidence_path, evidence_line = deviation["evidence"].rsplit(":", 1)
    evidence_file = repo / evidence_path
    assert evidence_file.is_file(), deviation["evidence"]
    assert 1 <= int(evidence_line) <= len(evidence_file.read_text().splitlines())

for path in (cell_dir / "result.json", cell_dir / "worker-report.md"):
    assert not re.search(r"BUDGET_EXCEEDED|max_size_ok|accuracy_at_max", path.read_text())

print(
    "VALID cell=hubbard-1d-lieb-wu--ed "
    f"runs={len(result['runs'])} core_h={result['core_hours_total']} "
    f"largest_L={result['runs'][-1]['size']} projection_L20_core_h={projection['projected_core_h']:.15g}"
)
