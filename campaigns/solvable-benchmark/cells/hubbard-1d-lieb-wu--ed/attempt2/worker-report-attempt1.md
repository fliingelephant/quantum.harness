# Hubbard 1D Lieb–Wu × ED worker report

`status_runtime = FAILED`: the cell stopped before implementation or submission because all three permitted Context7 resolutions for the current XDiag.jl API returned only `fetch failed`.

The method itself is in scope: `skills/method-ed/SKILL.md:41` explicitly supports an exact small-cluster oracle. The selected route was matrix-free Lanczos in the half-filled `N_up=N_down=L/2` sector, using XDiag.jl as required by `skills/method-ed/SKILL.md:88`.

The checkout requires Context7 for current library API documentation and forbids silently replacing a failed documented workflow. R8 authorizes bypassing interaction gates only and directs unabsorbed blockers to `FAILED`, so the local XDiag reference was not substituted for the failed current-doc lookup. No physics run, Slurm submission, remote environment, oracle execution, or billed core-hour occurred.

The empty ladder figure records the absence of ED rungs and shows only the oracle card's documented thermodynamic `U=4` anchor for context.
