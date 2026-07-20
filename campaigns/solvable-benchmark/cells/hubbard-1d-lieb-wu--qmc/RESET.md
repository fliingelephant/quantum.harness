# RESET — hubbard-1d-lieb-wu--qmc (user-directed, 2026-07-21)

Attempt 1 was killed: narrow-long job geometry is banned. Hard caps now:
walltime request ≤ 3 h AND cores × wall ≤ 100 core·h; use the widest core
count the kernel productively supports (measure once, briefly). Reuse scripts/env in this dir. Killed run was L=62 on 1 core; QMC chains parallelize: go wide.
Prior stdout archived as worker-stdout.attempt1.log. Go straight to the
largest size fitting the caps; bisect down on failure. Append runs to
result.json; keep whatever prior evidence exists.
