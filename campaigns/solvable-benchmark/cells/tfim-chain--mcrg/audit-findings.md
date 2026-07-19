# Audit findings — redo 1 (R13)

Your FAILED verdict was premature by one selection. The GPU-route evidence is
valid and PRESERVED (cuda install timeout job 10006399, cuDNN-missing failure
job 10006554) — do not delete or re-run it. But `skills/using-jax/SKILL.md`
explicitly allows the CPU platform ("CPU for debug/local preview, single GPU
for serious JAX runs"; "No GPU → default CPU and say so") — its no-fallback
rule forbids only SILENT fallback after a GPU selection. With this cluster's
JAX-GPU stack proven broken (no cuDNN), the card's own logic directs an
EXPLICIT CPU selection. Per R3/R5, attempt is therefore still mandatory:

- Load the existing result.json; KEEP its runs and deviations; append new runs.
- Select platform=CPU explicitly (record in choices.json with the card line),
  vmap over walkers on i64m512u (64 CPU cores; float32 sampling as before).
- Run the smoke + ladder per your original plan; each single run ≤ 100 core·h;
  the cell fuse already has ~3 core·h consumed against 200.
- If CPU throughput makes even the smallest production rung exceed the
  single-run cap, document the measured rate and the projection — that is then
  a legal budget-geometry/hard-wall verdict.
