# RESET — ising-2d-onsager--mcrg (user-directed, 2026-07-21)

Attempt 1 was killed: narrow-long job geometry is banned. Hard caps now:
walltime request ≤ 3 h AND cores × wall ≤ 100 core·h; use the widest core
count the kernel productively supports (measure once, briefly). Prior partial evidence in this dir (21.1 core-h spent, sampling healthy). MC sampling parallelizes across chains: go wide.
Prior stdout archived as worker-stdout.attempt1.log. Go straight to the
largest size fitting the caps; bisect down on failure. Append runs to
result.json; keep whatever prior evidence exists.
