# INVALID: first experiment run (2026-12-29, ~11:49-12:01)

Do NOT use, cite or interpret anything in this directory.

Run with the Heston Fourier pricer using a fixed 64-node Gauss-Legendre rule.
Validation afterwards showed delta errors up to 0.13-0.23 and dV/dv errors in the
hundreds on simulated states of these very cells (measured against 2048-node
rules). All strategies that use Heston Greeks (HESTON, MV, DV, MIS) are affected;
DV is the most exposed (ratio of two dV/dv). The verdicts in `hypotheses.md`
(including the H2/H4 "SUPPORTED" rows) were produced from these defective values
and have no evidential value.

It is kept only as a record of what happened (see Deviations log in
docs/preregistration.md). It was never used to change a hypothesis or a decision
rule; the pre-registration is untouched.
