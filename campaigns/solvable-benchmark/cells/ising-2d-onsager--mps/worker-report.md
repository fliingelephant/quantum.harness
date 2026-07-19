# ising-2d-onsager × mps worker report

`status_runtime = UNSUITABLE`. The requested model is the classical square-lattice
Ising Boltzmann ensemble on a periodic two-dimensional torus, with `J = 1` and
finite-torus `log(Z)` as the default exact comparison
(`.knowledge/solvable/ising-2d-onsager/ORACLE.md:7-14,34-38`).

The MPS card defines its wavefunction method for one-dimensional and narrow
quasi-one-dimensional systems (`skills/method-mps/SKILL.md:3,10,45-49`). It
explicitly routes both genuinely two-dimensional systems and classical
statistical-mechanics tensor networks elsewhere (`skills/method-mps/SKILL.md:63-70`),
then requires a goal outside 1D/quasi-1D to be recognized before setup
(`skills/method-mps/SKILL.md:74`). Treating the row transfer matrix as a different
one-dimensional quantum Hamiltonian would be a forbidden model reformulation,
not an execution of this card on the requested classical model.

The scope gate therefore ended the cell before algorithm selection, software
selection, environment creation, oracle execution, or Slurm submission. There
were zero runs, zero requested or consumed core-hours, and no deviations.
`ladder.png` records the empty ladder without fabricating numerical data.
