# tfim-chain × peps

**Runtime status: UNSUITABLE.** No physics run or Slurm submission was made; cumulative and largest-run cost are both `0.0` core·h.

## Confirmed setup

The requested oracle is the 1D transverse-field Ising chain
`H = −J Σᵢ σᶻᵢσᶻᵢ₊₁ − h Σᵢ σˣᵢ`, with PBC, Pauli operators, and default
`J = h = 1` (`.knowledge/solvable/tfim-chain/ORACLE.md:7-9`).

## Scope evidence

The binding method card states:

> “Projected Entangled Pair States and associated contraction methods (CTMRG, simple/full update, variational optimization) for two-dimensional quantum and classical lattice problems, with CTMRG as the default environment-contraction route.”
>
> — `skills/method-peps/SKILL.md:32`

Its enumerated uses are infinite 2D classical partition functions and PEPS
environment contraction through CTMRG (`skills/method-peps/SKILL.md:36-43`),
and it explicitly says it is not the full recipe for finite PEPS contraction
(`skills/method-peps/SKILL.md:45-49`). The requested TFIM chain is one-dimensional.
The card's runnable onboarding route instead constructs the 2D classical Ising
partition function (`skills/method-peps/SKILL.md:53-58`); using that route would
substitute both model and target quantity, which R4 forbids.

The applicability check therefore terminates the cell at procedure step 1.
PEPSKit parameters, a size ladder, the exact oracle executable, and R14
monitoring do not apply because no submission was authorized after the scope
exclusion.

## Artifacts

- `choices.json` — auto-confirmed setup and applicability decision.
- `result.json` — machine-readable raw status with an empty run list.
- `run.log` — scope-gate event record.
- `plot_ladder.py`, `ladder.svg`, `ladder.png` — reproducible empty-ladder figure.

Re-render the plot with:

```bash
python3 campaigns/solvable-benchmark/cells/tfim-chain--peps/plot_ladder.py
magick -font /System/Library/Fonts/HelveticaNeue.ttc -density 300 campaigns/solvable-benchmark/cells/tfim-chain--peps/ladder.svg campaigns/solvable-benchmark/cells/tfim-chain--peps/ladder.png
```
