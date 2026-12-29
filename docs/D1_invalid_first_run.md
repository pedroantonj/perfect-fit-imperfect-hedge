# Note on the invalidated first experiment run (2026-12-29, ~11:49-12:01)

The tables and verdicts of this run were removed from the published tree (see deviation D3 in
`docs/preregistration.md`); they remain only in git history and in local, git-ignored storage.
Do NOT use, cite or interpret them.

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

What the valid re-run showed relative to it: values for the pure Heston, minimum-variance and
wrong-parameter strategies were nearly identical; the main difference was the delta-vega
strategy net of costs (RMSE/premium of 14.8 in the 1-month ATM cell, 0.13 after the fix).
