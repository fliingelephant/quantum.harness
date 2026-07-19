#!/usr/bin/env python3
"""Audit binding cell records against fetched scheduler evidence."""

from __future__ import annotations

import json
import math
from pathlib import Path


CELL_DIR = Path(__file__).resolve().parent
ROOT = CELL_DIR.parents[3]
RESULTS = ROOT / "results"


def assert_finite(value: object) -> None:
    if isinstance(value, float):
        assert math.isfinite(value), value
    elif isinstance(value, list):
        for item in value:
            assert_finite(item)
    elif isinstance(value, dict):
        for item in value.values():
            assert_finite(item)


def main() -> None:
    result = json.loads((CELL_DIR / "result.json").read_text())
    choices = json.loads((CELL_DIR / "choices.json").read_text())
    records = json.loads((CELL_DIR / "run-records.json").read_text())
    bootstrap = json.loads((ROOT / "campaigns/solvable-benchmark/bootstrap.json").read_text())

    assert result["cell"] == "ising-2d-onsager--ltrg"
    assert result["base_commit"] == bootstrap["base_commit"]
    assert result["worker_model"] == bootstrap["worker_model"] == "gpt-5.6-sol"
    assert result["status_runtime"] == "COMPLETED"
    assert result["failure"] is None and result["unsuitable"] is None
    assert result["deviations"] == json.loads((CELL_DIR / "deviations-cell.json").read_text())
    assert result["remote_cleanup"]["removed"] is True
    assert result["remote_cleanup"]["verification"] == "CLEANUP_OK"
    assert len(result["runs"]) == len(records)
    assert_finite(result)

    sacct_total = 0.0
    for run, record in zip(result["runs"], records, strict=True):
        assert run["run_id"] == record["run_id"]
        line = (RESULTS / run["run_id"] / "sacct.txt").read_text().splitlines()[0]
        fields = line.split("|")
        assert run["slurm_job"] == int(fields[0])
        assert run["state"] == fields[1]
        assert run["exit_code"] == fields[2]
        assert run["wall_s"] == int(fields[4])
        expected_core_h = int(fields[5]) / 3600
        assert math.isclose(run["core_h_sacct"], expected_core_h, rel_tol=0, abs_tol=1e-15)
        assert run["timeline"] == {"submitted": fields[6], "started": fields[7], "ended": fields[8]}
        assert run["pending_reason"] == record.get("initial_pending_reason")
        assert run["core_h_request"] <= 100.0
        assert {"PD->R", "tail-progress", "sacct"} <= {event["event"] for event in run["monitor_events"]}
        assert [obs["name"] for obs in run["obs"]] == [
            "internal_energy_per_site",
            "free_energy_per_site",
            "logz_per_site",
        ]
        assert all(obs["sigma"] is None for obs in run["obs"])
        sacct_total += expected_core_h

    assert math.isclose(result["core_hours_total"], sacct_total, rel_tol=0, abs_tol=1e-15)
    assert math.isclose(result["largest_single_run_core_h"], max(run["core_h_sacct"] for run in result["runs"]), rel_tol=0, abs_tol=1e-15)
    assert result["core_hours_total"] < 200.0 and not result["fuse_tripped"]
    assert result["ladder_termination"]["projected_next_core_h"] > result["ladder_termination"]["limit_core_h"]
    assert len(result["validated_ladder_run_ids"]) == 9
    validated = [next(run for run in result["runs"] if run["run_id"] == run_id) for run_id in result["validated_ladder_run_ids"]]
    assert [run["size"] for run in validated] == [4, 8, 16, 32, 64, 128, 256, 512, 1024]
    assert all(run["diagnostics"]["delta_beta"] == 5e-4 for run in validated)
    assert all(run["diagnostics"]["side_min_rows"] == 8192 for run in validated)
    assert all(run["state"] == "COMPLETED" for run in validated)

    for choice in choices:
        path_text, line_text = choice["card_ref"].rsplit(":", 1)
        path = ROOT / path_text
        lines = path.read_text().splitlines()
        line_number = int(line_text)
        assert 1 <= line_number <= len(lines)
        assert lines[line_number - 1].strip()

    required = {
        "brief.md",
        "choices.json",
        "result.json",
        "worker-report.md",
        "run.log",
        "Project.toml",
        "Manifest.toml",
        "ladder.png",
        "ladder.pdf",
    }
    assert required <= {path.name for path in CELL_DIR.iterdir() if path.is_file()}
    for artifact in result["artifacts"]:
        assert (CELL_DIR / artifact).is_file(), artifact

    print(
        "AUDIT_OK "
        f"runs={len(result['runs'])} "
        f"core_hours_total={result['core_hours_total']:.12f} "
        f"largest_single={result['largest_single_run_core_h']:.12f} "
        f"choices={len(choices)} artifacts={len(result['artifacts'])}"
    )


if __name__ == "__main__":
    main()
