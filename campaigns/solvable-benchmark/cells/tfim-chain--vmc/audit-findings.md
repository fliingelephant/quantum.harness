# Audit findings — redo 1 (R13)

Your previous attempt recorded UNSUITABLE citing `skills/method-vmc/SKILL.md:45`
("1D chains — DMRG is cheaper and more accurate"). REJECTED: that line is under
"When NOT to use" — efficiency/routing advice, not a domain exclusion. VMC can
express and compute the 1D TFIM chain (NetKet supports 1D lattices natively),
and R4 forbids switching to DMRG regardless of the advice. Per R5, attempt is
mandatory: select software per the card, build the ansatz, run the ladder on
hpc2 within budget, record real numbers vs the oracle.
