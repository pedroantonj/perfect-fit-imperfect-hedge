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
(empty)
