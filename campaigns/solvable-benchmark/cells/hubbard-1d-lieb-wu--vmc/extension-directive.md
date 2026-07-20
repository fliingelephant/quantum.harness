# EXTENSION DIRECTIVE — hubbard-1d-lieb-wu--vmc (user-directed size-first bisection)

Appended to your brief. The cell's attempt-1 record is ACCEPTED and preserved:
do NOT delete or rewrite existing runs in result.json — append. Prior stdout is
archived as worker-stdout.attempt1.log; reuse the cell's uv env, hubbard_vmc.py,
submit_rung.sh, and measured rates.

Why this extension: the ladder doubled 6→12→24 and hit a reproducible
convergence wall at L=24 (three predeclared gates failed, twice, incl. after
the card's SR/decorrelation remedies). That bounds the frontier only as
[12, 24). Under R3 as amended (SIZE-FIRST), the campaign's primary question is
the LARGEST size passing the predeclared gates — bisect the interval.

Directive: using the remedied stability configuration of job 10011696
(diag_shift 0.1, 32 chains, sweep 4L, burn-in 32) and the SAME three-seed
protocol and gates (variance reduction per seed, seed spread <0.02/site, tail
drift <0.01/site, R̂ <1.1), run L=18. If it passes → L=20, then L=22; if it
fails → L=14, then L=16. Stop when the largest passing L is bracketed to ±2
sites. Geometry per amended R2: measure chain-parallel CPU scaling once on the
first rung and request the widest core count it productively supports
(wide-short), walltime = measured rate +50%.

Record keeping: append runs to result.json (update largest-passing/stopping
fields), append an "Extension" section to worker-report.md and new entries to
choices.json, re-render the ladder figure including new rungs. Full R14
monitoring per brief; R12 cleanup of BOTH remote roots (harness-runs/ AND
results/). Budget: 25.57 core·h spent counts toward the 200 fuse; per-run cap
100 unchanged. status_runtime stays FAILED (the wall stands); the extension
sharpens where it is.
