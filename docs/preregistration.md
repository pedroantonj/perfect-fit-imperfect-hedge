# Pre-registration (frozen before running the Phase 4 experiments)

Written 2026-12-29, before any confirmatory run. Any change after the first run
must be appended to the "Deviations log" at the bottom, never edited in place.
All data are **synthetic** (simulated Heston paths with illustrative parameters,
not calibrated to any market). Conclusions concern models in simulated worlds,
not the S&P 500.

## Disclosure of exploratory pilot
During implementation (Phase 3) one pilot run was inspected (1 seed, base
parameters, ATM, T = 0.25, N = 40, 4000 paths). It showed the pure Heston delta
with a *higher* hedging standard deviation than the Black-Scholes delta at
vol 0.2, and the minimum-variance delta lowest. H2 below is derived from that
pilot, so it is **not a clean confirmatory test**; H1, H3, H4, H5 were stated
from theory before any further look.

## Setting
- True world: Heston under the real-world measure, price drift mu = 0.05, the
  base parameters in `configs/default.toml` (v0 = theta = 0.04, kappa = 2,
  xi = 0.3, rho = -0.7), r = 0.02, q = 0. Feller holds.
- Instrument: short one European call, strike K = m * S0, S0 = 100, with
  moneyness m in {0.9, 1.0, 1.1} and maturity T in {1/12, 1/4, 1/2} years
  (9 cells). The seller receives the **true Heston price** as premium.
- Simulation: Euler full truncation, 960 steps per path, 5000 paths
  (2500 antithetic pairs), master seed 20270115; each cell uses an independent
  stream spawned from the master seed. All strategies in a cell share the same
  paths (paired comparison).
- Rebalancing: N in {5, 10, 20, 40, 80, 160} equally spaced dates.
  **Primary N = 40**, secondary N = 160.
- Hedger observes the variance state v exactly (an advantage over real life,
  stated as a limitation).

## Strategies
- BS: Black-Scholes delta with the Black-Scholes implied vol of the option at
  t = 0 (from the true Heston price), held fixed.
- HESTON: Heston delta, true parameters.
- MV: minimum-variance delta, true parameters: Delta + (rho xi / S) dV/dv.
- DV: delta-vega using a second call with the same strike and maturity 2T, true
  parameters, closed at its true-model value at T.
- MIS: Heston delta with misspecified parameters (rho = -0.3, xi = 0.2; v0,
  kappa, theta correct).

## Metrics
- **Primary:** RMSE of the discounted hedging P&L divided by the initial premium,
  without transaction costs.
- Secondary: expected shortfall at 95% (reported as a positive loss), mean and
  standard deviation of P&L, turnover, and the same metrics net of proportional
  costs of 0.1% of traded notional (stock and option trades).
- Uncertainty: percentile bootstrap (1000 resamples, 95%) of paired differences
  of the primary metric between strategies, resampling paths jointly.

## Hypotheses (falsifiable) and decision rules
A comparison "holds in a cell" if the point estimate has the stated sign and the
95% bootstrap CI of the paired difference excludes 0.

- **H1 (theory):** MV has lower primary metric than HESTON. Supported if it
  holds in at least 8 of 9 cells at N = 40.
- **H2 (pilot-derived, exploratory):** BS has lower primary metric than HESTON
  for rho = -0.7. Supported if it holds in at least 6 of 9 cells at N = 40.
- **H3 (incompleteness):** stock-only strategies (BS, HESTON, MV) do not reach
  the 1/sqrt(N) rate: for the ATM, T = 1/4 cell, the log-log slope of the
  primary metric between N = 40 and N = 160 is greater than -0.25 for each of
  them (the unhedged vol risk is irreducible by rebalancing more often).
  Supported if true for all three.
- **H4 (delta-vega):** DV has lower primary metric than MV at N = 40 in at least
  8 of 9 cells, and the ratio DV/MV of the cost-inclusive metric is larger than
  the ratio without costs in at least 6 of 9 cells (costs erode the advantage).
- **H5 (misspecification):** MIS has higher primary metric than HESTON in at
  least 8 of 9 cells at N = 40.

All 9 cells are reported whatever the outcome. No multiplicity correction is
applied; the cell counts above are the decision rules and results are descriptive.

## Robustness (descriptive only, no confirmatory claims)
ATM, T = 1/4, N in {20, 80}, all strategies, with alternative parameter sets:
rho = 0; rho = -0.3; (kappa = 3, xi = 0.45, rho = -0.7). Prediction: with
rho = 0 the gap between MV and HESTON vanishes.

## Not claimed
No claim about real markets, about calibration quality, or of universal
superiority of any strategy. Failed hypotheses are reported as failed.

## Deviations log
Append-only. Nothing above this line has been edited since the freeze
(the SHA-256 in docs/preregistration.sha256 is of the file with this section reading
"(empty)"; verified to match after adding D1).

**D1 - 2026-12-29, first run invalidated (numerical defect, not a design change).**
The first full run used a Heston Fourier pricer with a fixed 64-node
Gauss-Legendre rule. After the run, an implausible figure (delta-vega RMSE with
costs of 14.8 premiums for the 1-month ATM cell) led to a check that showed
delta errors up to 0.2 and dV/dv errors in the hundreds on simulated states of
the experiment's own cells. The run is void (results/invalid_run1/). Honest
disclosure: the auto-generated hypothesis table of that run was displayed in the
same console output as the anomaly, so it was seen before the defect was
diagnosed. It was NOT used to change any hypothesis, metric, decision rule,
parameter, N grid, seed or cell. The pricer was replaced by a
convergence-controlled quadrature (n vs 2n nodes, plus a truncation check on
[U, 2U], errors raised rather than returned silently; tolerances fixed in code:
price 1e-8, delta 1e-8, dV/dv 1e-6 absolute, 1e-8 relative) and validated against
scipy.integrate.quad_vec on hard states before the re-run. The experiment is
re-run with the identical design above. Operational changes with no effect on
values: work split per (cell, N), shared evaluation of identical Fourier
integrals between strategies.

**D2 - 2026-12-29, quadrature tolerances loosened AFTER seeing a failure (disclosed).**
D1 set absolute tolerances of 1e-8 for price and delta. On the state that broke
the original 2048-node cap (k=159, v=0, S/K=1.31, tau=T/160) the integral needs
U x4 and 32768 nodes, and there the n-vs-2n difference is floating-point noise
(price 1.1e-6, delta 3.9e-8) that does not decrease with more nodes, so 1e-8 is
unattainable in double precision. Tolerances were then set from the effect on the
primary metric (derivation in the comment above TOL_* in src/pfih/models/heston.py):
price 1e-5, delta 1e-5, dV/dv 1e-6 (absolute; relative 1e-8 unchanged). This
choice was made after observing the failure, not before; it does not touch any
hypothesis, metric or decision rule. Additional safeguards: errors are raised, the
runner logs failed tasks, and every accepted evaluation passed both the n-vs-2n
and the tail test.

**D3 - 2026-12-29, invalid first-run results removed from the published tree.**
The tables and hypothesis verdicts of the invalidated first run (D1) were deleted from the
working tree to avoid their being cited by mistake; a note remains in
`docs/D1_invalid_first_run.md`. They stay in git history and in local git-ignored storage.
No result of the valid run was affected.

**D4 - 2026-12-29, fresh-seed replication of N = 40.** To make the verdicts independent of the first
(invalidated) run, N = 40 was repeated with seed 20270116 and 3000 paths per cell (instead of 5000) because
of a time budget. Design, strategies, metric and decision rules unchanged; configuration in
`configs/replication.toml`. H3 (needs N = 160) was not replicated.

**D5 - 2026-12-29, how much evidential weight this document has.** Everything in this repository was written
and committed by the author on the same day, so the SHA-256 and the commit order are not independent evidence
that the hypotheses preceded the data. Also, before the repository was published its git history was rewritten
(non-research files and personal notes were removed; commit dates, authors and messages were kept), so the
commit history cannot corroborate ordering either. Read this file as hypotheses and decision rules *written
before the confirmatory runs, self-reported*, not as a registered pre-registration.

