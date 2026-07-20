# AUDIT FINDINGS — hubbard-1d-lieb-wu--ed (R13 redo, one allowed)

Orchestrator audit, 2026-07-20. Read after the brief; narrows, never replaces it.

## Rejected: FAILED with zero runs over a docs-CLI outage (R3/R5/R8)

You declared the cell FAILED at stage "current-documentation-resolution"
after three `npx ctx7` fetch failures, with zero Slurm submissions and zero
core·h. That mis-applies every rule involved:

1. The ctx7 mandate comes from the global `~/.codex/AGENTS.md` doc policy,
   whose remedy for failure is *inform the user before substituting* — an
   interaction gate. R8 overrides interaction gates for this campaign and
   prescribes the fork rule: choose the reading that best serves the
   Objective and RECORD A DEVIATION. A recorded deviation IS the non-silent
   fallback in a zero-interaction campaign.
2. Campaign precedent (accepted, committed): the tfim-chain--qmc worker hit
   the same situation — "Context7 had no index entry for the selected Julia
   packages; used the official package documentation instead" — recorded it
   as an R7 deviation, and completed the cell. Follow it.
3. No external docs are required at all. R4 makes the repo's cards the spec,
   and the harness ships the canonical XDiag documentation:
   `skills/using-xdiag/SKILL.md` and
   `skills/using-xdiag/references/xdiag-api.md`. The accepted
   tfim-chain--ed cell built the same route (Electron-analogue OpSum,
   eig0, precision/seed knobs) from exactly these files, and its committed
   record already documents the one real API drift you'd care about:
   installed XDiag v0.5.0 wants `backend` as a keyword, not positional
   (see cells/tfim-chain--ed/result.json deviations, and the same finding
   independently in cells/ising-2d-onsager--ed). Current-version
   resolution is therefore already in the campaign record.
4. A third-party docs service being unreachable is not a hard wall of the
   method, the software, or the cluster (R3's wall list: crash, OOM,
   convergence failure after remedies). FAILED requires evidence of a
   method/compute wall; run.log:18 evidences only a network fetch failure.

## Redo scope

1. Proceed with the route you already selected (matrix-free Lanczos, XDiag,
   fixed N↑=N↓=L/2 sector) using the repo's XDiag card + API reference as
   the documentation of record. Record one deviation: ctx7 unreachable
   (evidence preserved in attempt-1 run.log), canonical in-repo tool docs
   used instead, per the qmc precedent.
2. Then run the cell normally per the brief: smoke, oracle comparison,
   R3 ladder with measured projections, R14 monitoring, R12 cleanup.
   Budget: full 200 core·h fuse available (0 spent); per-run cap 100.
3. Preserve attempt-1 evidence (run.log, result.json, ladder figure) —
   rename or fold them into the record; do not erase the documented outage.
