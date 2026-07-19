#!/usr/bin/env python3
"""Assemble the cell's fetched Slurm evidence into the binding result schema."""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path


CELL = "ising-2d-onsager--ltrg"
BASE_COMMIT = "e9fea1c13a3ea1fc841b20691f5003fbecfec7ea"
ORACLE_U = -math.sqrt(2.0)
ORACLE_F = -2.1096511446082067
ORACLE_LOGZ = 0.9296953983416099
ROOT = Path(__file__).resolve().parents[4]
CELL_DIR = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
SCAN_DIR = RESULTS / "ising-2d-onsager--ltrg-redo-validated-dc-scan"
VALIDATED_RUN_IDS = {
    4: "ising-2d-onsager--ltrg-redo-validated-Dc4",
    8: "ising-2d-onsager--ltrg-redo-validated-Dc8",
    16: "ising-2d-onsager--ltrg-redo-validated-Dc16",
    32: "ising-2d-onsager--ltrg-redo-validated-Dc32",
    64: "ising-2d-onsager--ltrg-redo-validated-Dc64",
    128: "ising-2d-onsager--ltrg-redo-validated-Dc128",
    256: "ising-2d-onsager--ltrg-redo-Dc256-h5e-4-r8192",
    512: "ising-2d-onsager--ltrg-redo-validated-Dc512",
    1024: "ising-2d-onsager--ltrg-redo-validated-Dc1024",
}
DIAGNOSIS_RUN_IDS = [
    "ising-2d-onsager--ltrg-redo-Dc256-h5e-3",
    "ising-2d-onsager--ltrg-redo-Dc256-h5e-5",
    "ising-2d-onsager--ltrg-redo-Dc256-h5e-4-r2048",
    "ising-2d-onsager--ltrg-redo-Dc256-h5e-4-r8192",
]


def wall_hours(value: str) -> float:
    parts = [int(part) for part in value.split(":" )]
    hours, minutes, seconds = parts
    return hours + minutes / 60 + seconds / 3600


def main() -> None:
    records = json.loads((CELL_DIR / "run-records.json").read_text())
    events = [json.loads(line) for line in (CELL_DIR / "monitor-events.jsonl").read_text().splitlines()]
    runs = []
    evidence_chunks = []

    for record in records:
        run_id = record["run_id"]
        fetched = RESULTS / run_id
        sacct_line = (fetched / "sacct.txt").read_text().splitlines()[0]
        fields = sacct_line.split("|")
        job, state, exit_code, cpus, elapsed, cpu_raw, submitted, started, ended, _ = fields
        assert int(job) == record["slurm_job"]
        assert int(cpus) == record["cpus"]

        rung = json.loads((fetched / "rung.json").read_text())
        value = float(rung["internal_energy_per_site"])
        free_energy = float(rung["free_energy_per_site"])
        logz = float(rung["points"][1]["logz_per_site"])
        run_events = [
            {"t": event["t"], "event": event["event"], "note": event["note"]}
            for event in events
            if event["run"] == run_id
        ]
        assert any(event["event"] == "PD->R" for event in run_events)
        assert any(event["event"] == "tail-progress" for event in run_events)
        assert any(event["event"] == "sacct" for event in run_events)

        runs.append(
            {
                "run_id": run_id,
                "size": record["size"],
                "max_rows": record["max_rows"],
                "slurm_job": record["slurm_job"],
                "partition": record["partition"],
                "state": state,
                "exit_code": exit_code,
                "core_h_request": record["cpus"] * wall_hours(record["walltime_request"]),
                "core_h_sacct": int(cpu_raw) / 3600,
                "wall_s": int(elapsed),
                "timeline": {"submitted": submitted, "started": started, "ended": ended},
                "pending_reason": record.get("initial_pending_reason"),
                "monitor_events": run_events,
                "obs": [
                    {
                        "name": "internal_energy_per_site",
                        "value": value,
                        "oracle": ORACLE_U,
                        "rel_err": abs((value - ORACLE_U) / ORACLE_U),
                        "sigma": None,
                    },
                    {
                        "name": "free_energy_per_site",
                        "value": free_energy,
                        "oracle": ORACLE_F,
                        "rel_err": abs((free_energy - ORACLE_F) / ORACLE_F),
                        "sigma": None,
                    },
                    {
                        "name": "logz_per_site",
                        "value": logz,
                        "oracle": ORACLE_LOGZ,
                        "rel_err": abs((logz - ORACLE_LOGZ) / ORACLE_LOGZ),
                        "sigma": None,
                    },
                ],
                "diagnostics": {
                    "all_converged": bool(rung["all_converged"]),
                    "delta_beta": float(rung["delta_beta"]),
                    "side_min_rows": int(rung.get("side_min_rows", rung.get("min_rows", 32))),
                    "free_energy_per_site": free_energy,
                    "max_discarded_weight": max(float(point["max_discarded"]) for point in rung["points"]),
                    "points": rung["points"],
                },
            }
        )
        evidence_chunks.extend(
            [
                f"===== {run_id} :: sacct =====\n{sacct_line}\n",
                f"===== {run_id} :: rung.json =====\n{json.dumps(rung, indent=2)}\n",
                f"===== {run_id} :: progress.log =====\n{(fetched / 'progress.log').read_text().rstrip()}\n",
                f"===== {run_id} :: monitor_events =====\n"
                + "\n".join(json.dumps(event, sort_keys=True) for event in run_events)
                + "\n",
            ]
        )

    total = sum(run["core_h_sacct"] for run in runs)
    run_by_id = {run["run_id"]: run for run in runs}
    assert set(VALIDATED_RUN_IDS.values()) <= set(run_by_id)
    assert set(DIAGNOSIS_RUN_IDS) <= set(run_by_id)

    scan_spec = json.loads((SCAN_DIR / "run_spec.json").read_text())
    for cell in scan_spec["cells"]:
        dc = int(cell["params"]["Dc"])
        run = run_by_id[VALIDATED_RUN_IDS[dc]]
        obs = {item["name"]: item for item in run["obs"]}
        manifest = {
            "status": "success",
            "params": cell["params"],
            "settings": scan_spec["settings"],
            "provenance": scan_spec["provenance"],
            "run_id": run["run_id"],
            "slurm_job": run["slurm_job"],
            "observables": {
                "internal_energy_per_site": obs["internal_energy_per_site"]["value"],
                "internal_energy_rel_err": obs["internal_energy_per_site"]["rel_err"],
                "free_energy_per_site": obs["free_energy_per_site"]["value"],
                "free_energy_rel_err": obs["free_energy_per_site"]["rel_err"],
                "logz_per_site": obs["logz_per_site"]["value"],
                "logz_rel_err": obs["logz_per_site"]["rel_err"],
            },
        }
        manifest_path = SCAN_DIR / "cells" / cell["cell_id"] / "manifest.json"
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    cleanup = json.loads((CELL_DIR / "cleanup-evidence.json").read_text())
    evidence_chunks.append(f"===== remote cleanup =====\n{json.dumps(cleanup, indent=2)}\n")
    result = {
        "cell": CELL,
        "base_commit": BASE_COMMIT,
        "worker_model": "gpt-5.6-sol",
        "method_route": "baseline single-layer LTRG contraction of the exact symmetric classical row transfer network",
        "software": "ITensors.jl 0.9.30",
        "status_runtime": "COMPLETED",
        "failure": None,
        "unsuitable": None,
        "runs": runs,
        "core_hours_total": total,
        "largest_single_run_core_h": max(run["core_h_sacct"] for run in runs),
        "fuse_tripped": total >= 200.0,
        "deviations": json.loads((CELL_DIR / "deviations-cell.json").read_text()),
        "remote_cleanup": cleanup,
        "diagnosis_run_ids": DIAGNOSIS_RUN_IDS,
        "validated_ladder_run_ids": [VALIDATED_RUN_IDS[dc] for dc in sorted(VALIDATED_RUN_IDS)],
        "ladder_termination": {
            "next_size": 2048,
            "anchor_size": 256,
            "anchor_core_h_sacct": next(run["core_h_sacct"] for run in runs if run["run_id"].endswith("-Dc256")),
            "projected_next_core_h": next(run["core_h_sacct"] for run in runs if run["run_id"].endswith("-Dc256")) * (2048 / 256) ** 3,
            "limit_core_h": 100.0,
            "cost_law": "O(Dc^3)",
        },
        "artifacts": [
            "Project.toml",
            "Manifest.toml",
            "ising_ltrg.jl",
            "run_ltrg.sh",
            "submit_rung.sh",
            "monitor_job.py",
            "assemble_results.py",
            "plot_ladder.py",
            "audit_cell.py",
            "run-records.json",
            "monitor-events.jsonl",
            "cleanup-evidence.json",
            "oracle-evidence.json",
            "dc-scan-axes.json",
            "dc-scan-settings.json",
            "dc-scan-provenance.json",
            "dc-scan-plan.json",
            "dc-scan-run-spec.json",
            "dc-scan.csv",
            "dc-scan-shape.json",
            "dc-scan.png",
            "run.log",
            "ladder.png",
            "ladder.pdf",
        ],
    }
    assert result["largest_single_run_core_h"] <= 100.0
    assert not result["fuse_tripped"]
    assert result["ladder_termination"]["projected_next_core_h"] > 100.0
    (CELL_DIR / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    (CELL_DIR / "run.log").write_text("\n".join(evidence_chunks))

    shutil.copyfile(SCAN_DIR / "parameter-scan.plan.json", CELL_DIR / "dc-scan-plan.json")
    shutil.copyfile(SCAN_DIR / "run_spec.json", CELL_DIR / "dc-scan-run-spec.json")

    manifest = RESULTS / records[-1]["run_id"] / "environment" / "Manifest.toml"
    shutil.copyfile(manifest, CELL_DIR / "Manifest.toml")


if __name__ == "__main__":
    main()
