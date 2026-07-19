# tfim-chain × peps worker report

`status_runtime = UNSUITABLE`. The requested observable is the finite periodic
one-dimensional transverse-field Ising chain ground-state energy per site at
`J = h = 1`, using Pauli operators. The PEPS card defines its contraction route
for “two-dimensional quantum and classical lattice problems”
(`skills/method-peps/SKILL.md:32`) and says not to use it as the full recipe for
finite PEPS contraction (`skills/method-peps/SKILL.md:45-48`).

The scope gate therefore ended the cell before software selection, PEPS
environment creation, oracle execution, or Slurm submission. There were zero
runs, zero requested or consumed core-hours, and no deviations. `ladder.png`
records the empty ladder without fabricating numerical data.
