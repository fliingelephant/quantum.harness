# hubbard-1d-lieb-wu × peps worker report

`status_runtime = UNSUITABLE`. The requested observable is the thermodynamic-limit
ground-state energy per site of the periodic, half-filled one-dimensional Hubbard
chain, with `t = 1`, `U > 0`, and `N_up = N_down = N/2`. The PEPS card defines
its method family for “two-dimensional quantum and classical lattice problems”
(`skills/method-peps/SKILL.md:32`) and says not to use the card as the full recipe
for optimizing an iPEPS ground state or finite PEPS contraction
(`skills/method-peps/SKILL.md:45-48`).

This is a domain exclusion, not advice to prefer a cheaper method. The scope gate
therefore ended the cell before software selection, environment setup, oracle
execution, or Slurm submission. There were zero runs, zero requested or consumed
core-hours, and no deviations. `ladder.png` records the empty ladder without
fabricating numerical data.
